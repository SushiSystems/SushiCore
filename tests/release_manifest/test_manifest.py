# test_manifest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the document a release manifest writes and the bytes a signature covers."""

import pytest

from sushicore.release_manifest.file_digest import FileDigest
from sushicore.release_manifest.install_additions import InstallAdditions
from sushicore.release_manifest.manifest import K_FORMAT_VERSION, ReleaseManifest

pytestmark = pytest.mark.small

K_FILE = FileDigest("bin/a.exe", "ab" * 32, 3)


def _manifest(**changes) -> ReleaseManifest:
    """Returns a manifest of one file, with *changes* applied."""
    fields = dict(product="sushiengine", version="0.1.0", platform="windows-x64",
                  bundled={"sushiruntime": "0.7.2", "sushiblas": "0.3.1"}, files=(K_FILE,))
    return ReleaseManifest(**{**fields, **changes})


def test_the_document_carries_the_format_version_and_every_field():
    document = _manifest(signature="c2ln").to_document()

    assert document == {
        "format_version": K_FORMAT_VERSION, "product": "sushiengine", "version": "0.1.0",
        "platform": "windows-x64", "bundled": {"sushiblas": "0.3.1", "sushiruntime": "0.7.2"},
        "files": [{"path": "bin/a.exe", "sha256": "ab" * 32, "size": 3}], "signature": "c2ln"}


def test_the_signed_payload_leaves_the_signature_out():
    assert _manifest().signed_payload() == _manifest(signature="c2ln").signed_payload()


def test_the_signed_payload_does_not_depend_on_the_order_bundled_was_given_in():
    reordered = _manifest(bundled={"sushiblas": "0.3.1", "sushiruntime": "0.7.2"})

    assert _manifest().signed_payload() == reordered.signed_payload()


@pytest.mark.parametrize("changes", [
    {"version": "0.1.1"}, {"platform": "linux-x64"}, {"bundled": {"sushiblas": "0.3.2"}},
    {"files": (FileDigest("bin/a.exe", "cd" * 32, 3),)},
])
def test_any_changed_field_changes_the_signed_payload(changes):
    assert _manifest(**changes).signed_payload() != _manifest().signed_payload()


def test_a_manifest_is_signed_only_when_it_carries_a_signature():
    assert not _manifest().is_signed()
    assert _manifest().with_signature("c2ln").is_signed()


K_ADDED = InstallAdditions(files=frozenset({"sushi-licence.jwt"}), folders=frozenset({"local"}))


def test_a_manifest_without_additions_writes_no_additions_key():
    assert "install_additions" not in _manifest().to_document()


def test_additions_are_written_sorted_under_their_own_key():
    added = InstallAdditions(files=frozenset({"b.jwt", "a.jwt"}), folders=frozenset({"local"}))

    assert _manifest(install_additions=added).to_document()["install_additions"] == {
        "files": ["a.jwt", "b.jwt"], "folders": ["local"]}


def test_the_additions_are_covered_by_the_signed_payload():
    assert _manifest(install_additions=K_ADDED).signed_payload() != _manifest().signed_payload()


def test_a_manifest_without_additions_keeps_the_payload_older_readers_signed():
    assert b"install_additions" not in _manifest().signed_payload()
