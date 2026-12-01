# test_intel_llvm.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The intel/llvm installer reuses, refreshes, downloads and cleans up a bundle under the toolchains folder."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

import pytest

from sushicore.deps_fragment import Download
from sushicore.errors import ConfigError
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.install_location import ToolkitInstall
from sushicore.provision.toolchains import intel_llvm
from sushicore.provision.toolchains.stamp import (
    read_toolchain_stamp, toolchains_dir, write_toolchain_stamp)

pytestmark = pytest.mark.medium

_URL = "http://example.invalid/a"
_RAW_PREFIX = "https://raw.githubusercontent.com/intel/llvm/"
_LICENCE_TEXT = "Apache License 2.0\n\n--- LLVM Exceptions to the Apache 2.0 License ----\n"
_LICENCE_PATH = Path("share") / "licenses" / "llvm-sycl" / "llvm" / "LICENSE.TXT"

#: A bundle with two top-level folders, so extraction keeps ``bin/clang++`` where it is.
_BUNDLE = ("bin/clang++", "lib/libsomething.so")


class _Pinner:
    """Answers a pin lookup with a fixed tag and counts the lookups."""

    def __init__(self, tag: str = "nightly-2", error: Exception | None = None) -> None:
        """Answer *tag*, or raise *error* when one is given."""
        self._tag = tag
        self._error = error
        self.lookups = 0

    def __call__(self, name: str) -> Download:
        """Count the lookup and answer the pinned download."""
        self.lookups += 1
        if self._error is not None:
            raise self._error
        return Download(name, self._tag, _URL, "0" * 64)


class _Fetcher:
    """Writes a tar.gz of the named members as the download, or raises *error*; counts the downloads.

    A raw GitHub URL, the licence text, is answered with *licence_text* or *licence_error* and
    listed in ``licence_urls``, so no test reaches the network.
    """

    def __init__(self, members: tuple[str, ...] | dict[str, bytes] = (),
                 error: Exception | None = None, licence_text: str = _LICENCE_TEXT,
                 licence_error: Exception | None = None) -> None:
        """Download an archive holding *members* (a name, or a name with its bytes), or fail with *error*."""
        self._members = (dict(members) if isinstance(members, dict)
                         else {name: b"binary" for name in members})
        self._error = error
        self._licence_text = licence_text
        self._licence_error = licence_error
        self.downloads = 0
        self.licence_urls: list[str] = []

    def __call__(self, url: str, dest: Path) -> None:
        """Count the download and write the archive to *dest*."""
        if url.startswith(_RAW_PREFIX):
            self.licence_urls.append(url)
            if self._licence_error is not None:
                raise self._licence_error
            dest.write_text(self._licence_text, encoding="utf-8")
            return
        self.downloads += 1
        if self._error is not None:
            raise self._error
        with tarfile.open(dest, "w:gz") as archive:
            for name, data in self._members.items():
                info = tarfile.TarInfo(name=name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))


def _linux_cfg() -> ProvisionSettings:
    """Build the configuration of a Linux host."""
    return ProvisionSettings(platform="linux")


def _install_clang(root: Path) -> None:
    """Put an empty compiler in the bundle folder, as an earlier install would have."""
    (root / "bin").mkdir(parents=True)
    (root / "bin" / "clang++").touch()


def _plant_licence(root: Path, text: str = _LICENCE_TEXT) -> None:
    """Put LLVM's licence text where an earlier install would have left it."""
    (root / _LICENCE_PATH).parent.mkdir(parents=True)
    (root / _LICENCE_PATH).write_text(text, encoding="utf-8")


class _CommitReader:
    """Answers a fixed commit for any compiler and lists the compilers it was asked about."""

    def __init__(self, commit: str | None) -> None:
        """Answer *commit*, which may be None for a compiler that names no intel/llvm commit."""
        self._commit = commit
        self.asked: list[Path] = []

    def __call__(self, clang: Path) -> str | None:
        """Record *clang* and answer the fixed commit."""
        self.asked.append(clang)
        return self._commit


def _licence_warnings(console) -> list[str]:
    """Return every warning that names the licence text."""
    return [text for text in console.texts("warn") if "licence text" in text]


def test_install_intel_llvm_reuses_an_existing_bundle(provision_home, recording_console):
    """Check that an installed bundle is returned with a warning and no release lookup."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    _plant_licence(root)
    pinner = _Pinner()

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=pinner, fetch=_Fetcher(), console=recording_console)

    assert result == str(root)
    assert pinner.lookups == 0
    assert recording_console.has_call("warn")  # no sanitizer runtime in the tree


def test_install_intel_llvm_dry_run_reports_without_downloading(provision_home, recording_console):
    """Check that a dry run names the bundle folder, downloads nothing and creates nothing."""
    root = toolchains_dir() / "llvm-sycl"
    fetcher = _Fetcher()

    result = intel_llvm.install_intel_llvm(_linux_cfg(), dry_run=True, fetch=fetcher,
                                           console=recording_console)

    assert result == str(root)
    assert fetcher.downloads == 0
    assert not root.exists()
    assert recording_console.has_call("info")


def test_install_intel_llvm_refresh_skips_when_tag_unchanged(provision_home, recording_console):
    """Check that a refresh at the recorded tag downloads nothing."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    write_toolchain_stamp(root, "intel/llvm", "nightly-1")
    fetcher = _Fetcher()

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, refresh=True,
        pin=_Pinner("nightly-1"), fetch=fetcher, console=recording_console)

    assert result == str(root)
    assert fetcher.downloads == 0


def test_install_intel_llvm_downloads_and_extracts_on_first_install(
        provision_home, recording_console):
    """Check that a first install extracts the bundle and records its tag."""
    root = toolchains_dir() / "llvm-sycl"

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False,
        pin=_Pinner("nightly-2"), fetch=_Fetcher(("bin/clang++",
                                                  "lib/libsomething.so")),
                                                  console=recording_console)

    assert result == str(root)
    assert (root / "bin" / "clang++").is_file()
    assert read_toolchain_stamp(root)["tag"] == "nightly-2"


def test_install_intel_llvm_stops_when_no_fragment_pins_the_bundle(
        provision_home, recording_console):
    """Check that a missing pin reaches the caller as the error that names the entry."""
    with pytest.raises(ConfigError):
        intel_llvm.install_intel_llvm(
            _linux_cfg(), dry_run=False, pin=_Pinner(error=ConfigError("no pin 'intel-llvm'")),
            console=recording_console)


def test_install_intel_llvm_cleans_up_on_download_failure_without_refresh(
        provision_home, recording_console):
    """Check that a failed first download removes the half-made bundle folder."""
    root = toolchains_dir() / "llvm-sycl"
    root.mkdir(parents=True)
    (root / "stray-file").touch()

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False,
        pin=_Pinner(), fetch=_Fetcher(error=OSError("network down")), console=recording_console)

    assert result is None
    assert not root.exists()


def test_install_intel_llvm_collapses_a_single_top_level_wrapper_dir(
        provision_home, recording_console):
    """Check that an archive wrapped in one folder installs with its contents at the bundle root."""
    root = toolchains_dir() / "llvm-sycl"

    intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False,
        pin=_Pinner(), fetch=_Fetcher(("wrap/bin/clang++",)), console=recording_console)

    assert (root / "bin" / "clang++").is_file()
    assert not (root / "wrap").exists()


def test_install_intel_llvm_leaves_an_unwrapped_layout_alone(provision_home, recording_console):
    """Check that an archive with several top-level folders installs them as they are."""
    root = toolchains_dir() / "llvm-sycl"

    intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False,
        pin=_Pinner(),
        fetch=_Fetcher(("bin/clang++", "lib/libsomething.so")), console=recording_console)

    assert (root / "bin" / "clang++").is_file()
    assert (root / "lib" / "libsomething.so").is_file()


def test_locate_reports_the_installed_bundle_with_its_stamped_tag(provision_home):
    """Check that locate returns the bundle root and the tag its stamp records."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    write_toolchain_stamp(root, "intel/llvm", "nightly-7")

    assert intel_llvm.INTEL_LLVM.locate(_linux_cfg()) == ToolkitInstall(root, "nightly-7")


def test_locate_reports_nothing_when_the_bundle_has_no_compiler(provision_home):
    """Check that locate returns None for a toolchains folder with no bundle."""
    assert intel_llvm.INTEL_LLVM.locate(_linux_cfg()) is None


def test_a_first_install_fetches_llvms_licence_text_at_the_pinned_tag(
        provision_home, recording_console):
    """Check that a bundle without a licence file gets LLVM's text from intel/llvm at its pinned tag."""
    root = toolchains_dir() / "llvm-sycl"
    fetcher = _Fetcher(_BUNDLE)

    intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner("nightly-2"), fetch=fetcher,
        console=recording_console)

    assert (root / _LICENCE_PATH).read_text(encoding="utf-8") == _LICENCE_TEXT
    assert fetcher.licence_urls == [
        "https://raw.githubusercontent.com/intel/llvm/nightly-2/llvm/LICENSE.TXT"]


def test_a_licence_file_the_bundle_carries_is_installed_without_a_fetch(
        provision_home, recording_console):
    """Check that a LICENSE.TXT at the bundle root is copied and nothing is fetched for it."""
    root = toolchains_dir() / "llvm-sycl"
    bundled = _LICENCE_TEXT + "bundled\n"
    fetcher = _Fetcher({"bin/clang++": b"binary", "LICENSE.TXT": bundled.encode()})

    intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner(), fetch=fetcher, console=recording_console)

    assert (root / _LICENCE_PATH).read_text(encoding="utf-8") == bundled
    assert fetcher.licence_urls == []


def test_a_licence_text_that_cannot_be_fetched_warns_once_and_keeps_the_bundle(
        provision_home, recording_console):
    """Check that a failed licence fetch leaves the installed bundle and one warning naming the text."""
    root = toolchains_dir() / "llvm-sycl"

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner(),
        fetch=_Fetcher(_BUNDLE, licence_error=OSError("offline")),
        console=recording_console)

    assert result == str(root)
    assert (root / "bin" / "clang++").is_file()
    assert len(_licence_warnings(recording_console)) == 1


@pytest.mark.parametrize("text", ["", "an unrelated page\n", "Apache License 2.0 without the clause\n"])
def test_a_fetched_text_that_is_not_the_licence_is_never_installed(
        provision_home, recording_console, text):
    """Check that an empty or foreign text writes no licence file and the bundle is still returned."""
    root = toolchains_dir() / "llvm-sycl"

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner(),
        fetch=_Fetcher(_BUNDLE, licence_text=text), console=recording_console)

    assert result == str(root)
    assert not (root / _LICENCE_PATH).exists()
    assert len(_licence_warnings(recording_console)) == 1


def test_a_present_install_without_the_licence_text_gets_it_at_its_stamped_tag(
        provision_home, recording_console):
    """Check that a bundle already on disk with no licence text gets it from intel/llvm at its tag."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    write_toolchain_stamp(root, "intel/llvm", "nightly-5")
    pinner = _Pinner()
    fetcher = _Fetcher()

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=pinner, fetch=fetcher, console=recording_console)

    assert result == str(root)
    assert (root / _LICENCE_PATH).read_text(encoding="utf-8") == _LICENCE_TEXT
    assert fetcher.licence_urls == [
        "https://raw.githubusercontent.com/intel/llvm/nightly-5/llvm/LICENSE.TXT"]
    assert pinner.lookups == 0


def test_a_present_install_with_the_licence_text_fetches_nothing(provision_home, recording_console):
    """Check that a bundle that already holds the licence text is left as it is, with no fetch."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    _plant_licence(root, _LICENCE_TEXT + "kept\n")
    fetcher = _Fetcher()
    reader = _CommitReader("a" * 40)

    intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner(), fetch=fetcher, console=recording_console,
        commit_reader=reader)

    assert fetcher.licence_urls == []
    assert reader.asked == []
    assert (root / _LICENCE_PATH).read_text(encoding="utf-8") == _LICENCE_TEXT + "kept\n"


def test_a_present_install_with_no_stamped_tag_gets_the_text_at_its_compilers_commit(
        provision_home, recording_console):
    """Check that an unstamped bundle's licence text is fetched at the commit its compiler names."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    fetcher = _Fetcher()
    reader = _CommitReader("0123456789abcdef0123456789abcdef01234567")

    intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner(), fetch=fetcher, console=recording_console,
        commit_reader=reader)

    assert fetcher.licence_urls == [
        "https://raw.githubusercontent.com/intel/llvm/"
        "0123456789abcdef0123456789abcdef01234567/llvm/LICENSE.TXT"]
    assert reader.asked == [root / "bin" / "clang++"]
    assert (root / _LICENCE_PATH).read_text(encoding="utf-8") == _LICENCE_TEXT


def test_a_same_tag_refresh_gets_the_missing_licence_text(provision_home, recording_console):
    """Check that a refresh that downloads nothing still installs the licence text at the tag."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    write_toolchain_stamp(root, "intel/llvm", "nightly-1")
    fetcher = _Fetcher()

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, refresh=True,
        pin=_Pinner("nightly-1"), fetch=fetcher, console=recording_console)

    assert result == str(root)
    assert fetcher.downloads == 0
    assert fetcher.licence_urls == [
        "https://raw.githubusercontent.com/intel/llvm/nightly-1/llvm/LICENSE.TXT"]
    assert (root / _LICENCE_PATH).read_text(encoding="utf-8") == _LICENCE_TEXT


def test_a_present_install_with_no_ref_and_no_network_warns_once_and_is_returned(
        provision_home, recording_console):
    """Check that an unstamped bundle whose compiler names no commit warns once and stays usable."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    fetcher = _Fetcher(licence_error=OSError("offline"))

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner(), fetch=fetcher, console=recording_console,
        commit_reader=_CommitReader(None))

    assert result == str(root)
    assert fetcher.licence_urls == []
    assert len(_licence_warnings(recording_console)) == 1
    assert not (root / _LICENCE_PATH).exists()


def test_a_present_install_whose_fetched_text_lacks_the_marker_gets_no_licence_file(
        provision_home, recording_console):
    """Check that a text without the LLVM Exceptions clause is not installed into a present bundle."""
    root = toolchains_dir() / "llvm-sycl"
    _install_clang(root)
    write_toolchain_stamp(root, "intel/llvm", "nightly-5")

    result = intel_llvm.install_intel_llvm(
        _linux_cfg(), dry_run=False, pin=_Pinner(),
        fetch=_Fetcher(licence_text="Apache License 2.0 without the clause\n"),
        console=recording_console)

    assert result == str(root)
    assert not (root / _LICENCE_PATH).exists()
    assert len(_licence_warnings(recording_console)) == 1
