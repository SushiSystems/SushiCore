# test_sushisycl_package.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The package of a SushiSYCL release is installed whole, kept current and never half replaced."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.errors import DigestMismatchError
from sushicore.provision.toolchains.driver_settings import read_driver_setting
from sushicore.provision.toolchains.stamp import read_toolchain_stamp
from sushicore.provision.toolchains.sushisycl_package import SushiSyclPackage

from .sushisycl_fakes import K_PACKAGE, K_SETTINGS, Releases, install_context, plant_package

pytestmark = pytest.mark.medium


def _release(version: str = "v0.0.2", files=K_PACKAGE) -> Releases:
    """Return a server of the package of *version*."""
    return Releases().publish("sushisycl", version, files)


def _provide(home, console, releases, **options) -> Path | None:
    """Provide the package to a run over *home*."""
    return SushiSyclPackage(releases.fetch).provide(
        install_context(home, releases, **options), console)


def _folder(home: Path) -> Path:
    """Return the folder of the package below *home*."""
    return home / "toolchains" / "sushisycl"


def test_a_missing_package_is_downloaded(tmp_path, recording_console):
    """Check the files, the version the folder is stamped with and that no scratch stays."""
    root = _provide(tmp_path, recording_console, _release())
    assert root == _folder(tmp_path)
    assert all((root / name).is_file() for name in K_PACKAGE)
    assert read_toolchain_stamp(root)["tag"] == "v0.0.2"
    assert [path.name for path in root.parent.iterdir()] == ["sushisycl"]


def test_the_pinned_package_is_not_downloaded_again(tmp_path, recording_console):
    """Check that a second run is offline."""
    releases = _release()
    _provide(tmp_path, recording_console, releases)
    releases.fetched.clear()
    assert _provide(tmp_path, recording_console, releases).samefile(_folder(tmp_path))
    assert releases.fetched == []


def test_an_older_package_is_replaced_and_its_tools_are_kept(tmp_path, recording_console):
    """Check that an upgrade drops the old files and carries the toolkit a person named."""
    root = _provide(tmp_path, recording_console, _release("v0.0.2", {**K_PACKAGE, "old": b""}))
    (root / "bin/sushisycl.toml").write_text(
        K_SETTINGS.replace("amd_tools = ''", "amd_tools = '/rocm'"), encoding="utf-8")
    _provide(tmp_path, recording_console, _release("v0.1.0"))
    assert read_toolchain_stamp(root)["tag"] == "v0.1.0"
    assert read_driver_setting(root, "amd_tools") == "/rocm"
    assert not (root / "old").exists()


def test_a_package_built_by_hand_is_not_replaced(tmp_path, recording_console):
    """Check that a tree without a stamp, installed from a checkout, stays."""
    releases = _release()
    plant_package(_folder(tmp_path))
    assert _provide(tmp_path, recording_console, releases) is not None
    assert releases.fetched == []


def test_a_package_a_person_named_is_used_as_it_is(tmp_path, recording_console):
    """Check that a named package starts no download below the dependency root."""
    releases = _release()
    named = plant_package(tmp_path / "mine")
    assert _provide(tmp_path / "home", recording_console, releases,
                    sushisycl_root=str(named)).samefile(named)
    assert releases.fetched == []


def test_the_package_of_setup_is_ours_before_and_after_the_install(tmp_path, recording_console):
    """Check a machine without a package and one that has it."""
    releases = _release()
    package, ctx = SushiSyclPackage(releases.fetch), install_context(tmp_path, releases)
    before = package.is_ours(ctx)
    package.provide(ctx, recording_console)
    assert (before, package.is_ours(ctx)) == (True, True)


def test_a_package_a_person_named_is_not_ours(tmp_path):
    """Check a setting that names a package and one that names none."""
    named = plant_package(tmp_path / "mine")
    package = SushiSyclPackage()
    assert not package.is_ours(install_context(tmp_path / "home", sushisycl_root=str(named)))
    assert not package.is_ours(install_context(tmp_path, sushisycl_root=str(tmp_path / "typo")))


def test_a_setting_that_names_no_package_is_an_error(tmp_path, recording_console):
    """Check that a typo is named and not answered with a download the build would not use."""
    releases = _release()
    assert _provide(tmp_path, recording_console, releases,
                    sushisycl_root=str(tmp_path / "typo")) is None
    assert "sushisycl_root" in recording_console.texts("error")[0]
    assert releases.fetched == []


@pytest.mark.parametrize("break_it", [
    lambda: (releases := _release("v0.1.0"), releases.lose("sushisycl"))[0],
    lambda: _release("v0.1.0", {"readme": b""}),
], ids=["offline", "no package in the archive"])
def test_a_failed_upgrade_keeps_the_older_package(tmp_path, recording_console, break_it):
    """Check that the run fails and that what worked before it still does."""
    root = _provide(tmp_path, recording_console, _release("v0.0.2"))
    assert _provide(tmp_path, recording_console, break_it()) is None
    assert read_toolchain_stamp(root)["tag"] == "v0.0.2"
    assert len(recording_console.texts("error")) == 1


def test_an_archive_with_another_digest_stops_the_run(tmp_path, recording_console):
    """Check that nothing of an archive that is not the pinned one is unpacked."""
    releases = _release()
    releases.spoil("sushisycl")
    with pytest.raises(DigestMismatchError):
        _provide(tmp_path, recording_console, releases)
    assert not _folder(tmp_path).exists()


def test_a_dry_run_writes_nothing(tmp_path, recording_console):
    """Check that it says where the package would go."""
    assert _provide(tmp_path, recording_console, _release(), dry_run=True) == _folder(tmp_path)
    assert str(_folder(tmp_path)) in recording_console.texts("info")[0]
    assert not _folder(tmp_path).exists()
