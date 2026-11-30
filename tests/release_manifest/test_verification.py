# test_verification.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests sealing a release tree and proving an unpacked one."""

import pytest

from sushicore.release_manifest.errors import ReleaseManifestError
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
