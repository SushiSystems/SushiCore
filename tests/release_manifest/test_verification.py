# test_verification.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests sealing a release tree and proving an unpacked one."""

from dataclasses import replace

import pytest

from sushicore.release_manifest.errors import (
    FileDifference,
    FileProblem,
    ReleaseManifestError,
    ReleaseRefusal,
)
from sushicore.release_manifest.install_additions import InstallAdditions
from sushicore.release_manifest.manifest import K_FILE_NAME
from sushicore.release_manifest.reader import read_release_manifest
from sushicore.release_manifest.verification import seal_release, verify_release
from sushicore.release_manifest.writer import write_release_manifest

pytestmark = pytest.mark.medium


class _Reversing:
    """Signs by reversing the payload behind a tag, and accepts exactly that signature."""

    def __init__(self, tag: bytes = b"publisher") -> None:
        self._tag = tag

    def sign(self, payload: bytes) -> bytes:
        return self._tag + payload[::-1]

    def is_signed_by_publisher(self, payload: bytes, signature: bytes) -> bool:
        return signature == self._tag + payload[::-1]


@pytest.fixture
def release(tmp_path):
    """A sealed release of two files under `tmp_path`."""
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "se_editor.exe").write_bytes(b"editor")
    (tmp_path / "notes.txt").write_bytes(b"notes")
    seal_release(tmp_path, "sushiengine", "0.1.0", "windows-x64", {"sushiblas": "0.3.1"},
                 _Reversing())
    return tmp_path


K_PLACED = InstallAdditions(files=frozenset({"sushi-licence.jwt"}),
                            folders=frozenset({"local", "logs"}))


def _place(root):
    """Writes what the Hub and a run add to a placed install: a licence and two run-time folders."""
    (root / "sushi-licence.jwt").write_bytes(b"token")
    (root / "local" / "cache").mkdir(parents=True)
    (root / "local" / "cache" / "state.db").write_bytes(b"state")
    (root / "logs").mkdir()
    (root / "logs" / "run.log").write_bytes(b"log")
    return root


def _refusal(root, additions=K_PLACED):
    """Returns the error `verify_release` raises for the tree at *root*."""
    with pytest.raises(ReleaseManifestError) as caught:
        verify_release(root, _Reversing(), additions=additions)
    return caught.value


def test_sealing_records_every_file_but_the_manifest_itself(release):
    manifest = read_release_manifest(release / K_FILE_NAME)

    assert [entry.path for entry in manifest.files] == ["bin/se_editor.exe", "notes.txt"]
    assert manifest.is_signed()


def test_a_sealed_tree_verifies_and_returns_its_manifest(release):
    manifest = verify_release(release, _Reversing())

    assert (manifest.product, manifest.version) == ("sushiengine", "0.1.0")


def test_a_changed_file_is_refused_and_named(release):
    (release / "bin" / "se_editor.exe").write_bytes(b"edited")

    with pytest.raises(ReleaseManifestError, match="bin/se_editor.exe: changed"):
        verify_release(release, _Reversing())


def test_an_added_file_is_refused_and_named(release):
    (release / "extra.dll").write_bytes(b"extra")

    with pytest.raises(ReleaseManifestError, match="extra.dll: not named by the manifest"):
        verify_release(release, _Reversing())


def test_a_signature_of_another_key_is_refused(release):
    with pytest.raises(ReleaseManifestError, match="is not signed by its publisher"):
        verify_release(release, _Reversing(b"someone else"))


def test_a_manifest_edited_after_signing_is_refused(release):
    manifest = read_release_manifest(release / K_FILE_NAME)
    write_release_manifest(release / K_FILE_NAME,
                           type(manifest)(manifest.product, "9.9.9", manifest.platform,
                                          manifest.bundled, manifest.files, manifest.signature))

    with pytest.raises(ReleaseManifestError, match="is not signed by its publisher"):
        verify_release(release, _Reversing())


def test_an_unsigned_release_is_refused(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"a")
    seal_release(tmp_path, "sushiengine", "0.1.0", "windows-x64", {}, None)

    with pytest.raises(ReleaseManifestError, match="is not signed"):
        verify_release(tmp_path, _Reversing())


def test_a_signature_that_is_not_base64_is_refused(release):
    manifest = read_release_manifest(release / K_FILE_NAME)
    write_release_manifest(release / K_FILE_NAME, manifest.with_signature("not base64!"))

    with pytest.raises(ReleaseManifestError, match="is not base64"):
        verify_release(release, _Reversing())


def test_a_placed_install_verifies_with_exactly_the_additions_it_gained(release):
    manifest = verify_release(_place(release), _Reversing(), additions=K_PLACED)

    assert manifest.version == "0.1.0"


def test_a_placed_install_is_refused_when_no_additions_are_named(release):
    with pytest.raises(ReleaseManifestError, match="sushi-licence.jwt: not named by the manifest"):
        verify_release(_place(release), _Reversing())


def test_a_placed_install_with_a_file_no_addition_names_is_refused(release):
    (_place(release) / "extra.dll").write_bytes(b"extra")

    assert _refusal(release).problems == (FileProblem("extra.dll", FileDifference.UNNAMED),)


@pytest.mark.parametrize("path", ["logs.txt", "logs_old/run.log", "local"])
def test_a_file_beside_an_allowed_folder_is_refused(tmp_path, path):
    (tmp_path / "a.txt").write_bytes(b"a")
    seal_release(tmp_path, "sushiengine", "0.1.0", "windows-x64", {}, _Reversing())
    (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / path).write_bytes(b"planted")

    additions = InstallAdditions(folders=frozenset({"logs", "local/cache"}))

    assert _refusal(tmp_path, additions).problems == (FileProblem(path, FileDifference.UNNAMED),)


def test_a_changed_file_is_refused_when_an_addition_also_names_it(release):
    (release / "notes.txt").write_bytes(b"edited")

    additions = InstallAdditions(files=frozenset({"notes.txt"}))

    assert _refusal(release, additions).problems == (
        FileProblem("notes.txt", FileDifference.CHANGED),)


def test_a_missing_file_is_refused_when_an_addition_also_names_it(release):
    (release / "notes.txt").unlink()

    additions = InstallAdditions(files=frozenset({"notes.txt"}))

    assert _refusal(release, additions).problems == (
        FileProblem("notes.txt", FileDifference.MISSING),)


def test_a_changed_file_inside_an_allowed_folder_is_refused(release):
    (release / "bin" / "se_editor.exe").write_bytes(b"edited")

    additions = InstallAdditions(folders=frozenset({"bin"}))

    assert _refusal(release, additions).problems == (
        FileProblem("bin/se_editor.exe", FileDifference.CHANGED),)


def test_a_differing_tree_is_refused_with_its_reason_and_paths_and_without_its_root(release):
    (release / "bin" / "se_editor.exe").write_bytes(b"edited")

    error = _refusal(release)

    assert (error.reason, error.problems) == (
        ReleaseRefusal.FILES_DIFFER, (FileProblem("bin/se_editor.exe", FileDifference.CHANGED),))
    assert str(error) == \
        "the release differs from its manifest in 1 file(s): bin/se_editor.exe: changed"


def test_a_signature_of_another_key_is_refused_with_its_reason_and_without_its_root(release):
    with pytest.raises(ReleaseManifestError) as caught:
        verify_release(release, _Reversing(b"someone else"))

    assert (caught.value.reason, caught.value.problems) == (
        ReleaseRefusal.NOT_SIGNED_BY_PUBLISHER, ())
    assert str(caught.value) == "the release is not signed by its publisher"


def test_an_unsigned_release_is_refused_with_its_reason(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"a")
    seal_release(tmp_path, "sushiengine", "0.1.0", "windows-x64", {}, None)

    assert _refusal(tmp_path).reason is ReleaseRefusal.UNSIGNED


def test_a_signature_that_is_not_base64_is_refused_with_its_reason(release):
    manifest = read_release_manifest(release / K_FILE_NAME)
    write_release_manifest(release / K_FILE_NAME, manifest.with_signature("not base64!"))

    assert _refusal(release).reason is ReleaseRefusal.SIGNATURE_NOT_BASE64


def test_a_missing_manifest_is_refused_with_its_reason_and_without_its_root(release):
    (release / K_FILE_NAME).unlink()

    error = _refusal(release)

    assert error.reason is ReleaseRefusal.MANIFEST_UNREADABLE
    assert str(error).startswith(f"its {K_FILE_NAME} cannot be read: ")
    assert str(release) not in str(error)


def test_a_malformed_manifest_is_refused_with_its_reason(release):
    (release / K_FILE_NAME).write_text("[]", encoding="utf-8")

    error = _refusal(release)

    assert (error.reason, str(error)) == (
        ReleaseRefusal.MANIFEST_MALFORMED, "the release manifest is not a JSON object")


def test_a_placed_install_verifies_with_the_additions_its_manifest_carries(tmp_path):
    (tmp_path / "notes.txt").write_bytes(b"notes")
    seal_release(tmp_path, "sushiengine", "0.1.0", "windows-x64", {}, _Reversing(), K_PLACED)
    _place(tmp_path)

    assert verify_release(tmp_path, _Reversing()).install_additions == K_PLACED


def test_a_changed_sealed_file_is_refused_though_the_manifest_carries_additions(tmp_path):
    (tmp_path / "notes.txt").write_bytes(b"notes")
    seal_release(tmp_path, "sushiengine", "0.1.0", "windows-x64", {}, _Reversing(), K_PLACED)
    _place(tmp_path)
    (tmp_path / "notes.txt").write_bytes(b"edited")

    assert _refusal(tmp_path, InstallAdditions()).problems == (
        FileProblem("notes.txt", FileDifference.CHANGED),)


def test_additions_edited_into_a_signed_manifest_are_refused(release):
    manifest = read_release_manifest(release / K_FILE_NAME)
    write_release_manifest(release / K_FILE_NAME,
                           replace(manifest, install_additions=K_PLACED))

    with pytest.raises(ReleaseManifestError, match="is not signed by its publisher"):
        verify_release(release, _Reversing())
