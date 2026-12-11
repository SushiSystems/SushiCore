# test_reader.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which release manifests the reader takes and which it refuses."""

import json

import pytest

from sushicore.release_manifest.errors import ReleaseManifestError
from sushicore.release_manifest.file_digest import FileDigest
from sushicore.release_manifest.install_additions import InstallAdditions
from sushicore.release_manifest.reader import parse_release_manifest, read_release_manifest

K_DOCUMENT = {
    "format_version": 1, "product": "sushiengine", "version": "0.1.0",
    "platform": "windows-x64", "bundled": {"sushiblas": "0.3.1"},
    "files": [{"path": "bin/b.dll", "sha256": "AB" * 32, "size": 7},
              {"path": "a.txt", "sha256": "cd" * 32, "size": 4}],
    "signature": "c2ln"}


def _text(**changes) -> str:
    """Returns the text of the sample document with *changes* applied."""
    return json.dumps({**K_DOCUMENT, **changes})


@pytest.mark.small
def test_a_version_1_document_is_read_with_its_files_sorted_and_digests_lower_cased():
    manifest = parse_release_manifest(_text())

    assert (manifest.product, manifest.version, manifest.platform) == \
        ("sushiengine", "0.1.0", "windows-x64")
    assert manifest.bundled == {"sushiblas": "0.3.1"}
    assert manifest.files == (FileDigest("a.txt", "cd" * 32, 4),
                              FileDigest("bin/b.dll", "ab" * 32, 7))
    assert manifest.signature == "c2ln"


@pytest.mark.small
@pytest.mark.parametrize("version", [2, 0, None, "1"])
def test_another_format_version_is_refused_naming_both_versions(version):
    with pytest.raises(ReleaseManifestError, match="this reader takes version 1"):
        parse_release_manifest(_text(format_version=version))


@pytest.mark.small
@pytest.mark.parametrize("text, message", [
    ("{not json", "is not JSON"),
    ("[]", "is not a JSON object"),
    (_text(product=""), "names no product"),
    (_text(version=3), "names no version"),
    (_text(files={}), "files are not a list"),
    (_text(bundled={"sushiblas": 3}), "bundled versions are not text"),
    (_text(files=[{"path": "../x", "sha256": "ab" * 32, "size": 1}]), "leaves the release root"),
    (_text(files=[{"path": "/x", "sha256": "ab" * 32, "size": 1}]), "leaves the release root"),
    (_text(files=[{"path": "x", "sha256": "ab", "size": 1}]), "holds no SHA-256"),
    (_text(files=[{"path": "x", "sha256": "ab" * 32, "size": -1}]), "holds no size"),
])
def test_a_malformed_document_is_refused_with_its_reason(text, message):
    with pytest.raises(ReleaseManifestError, match=message):
        parse_release_manifest(text)


@pytest.mark.medium
def test_a_manifest_file_is_read_and_a_missing_one_is_refused(tmp_path):
    path = tmp_path / "sushi-release.json"
    path.write_text(_text(), encoding="utf-8")

    assert read_release_manifest(path).product == "sushiengine"
    with pytest.raises(ReleaseManifestError, match="cannot be read"):
        read_release_manifest(tmp_path / "absent.json")


@pytest.mark.small
def test_a_document_without_the_additions_key_reads_as_no_additions():
    assert parse_release_manifest(_text()).install_additions == InstallAdditions()


@pytest.mark.small
def test_the_additions_of_a_document_are_read():
    manifest = parse_release_manifest(_text(install_additions={
        "files": ["sushi-licence.jwt"], "folders": ["local"]}))

    assert manifest.install_additions == InstallAdditions(
        files=frozenset({"sushi-licence.jwt"}), folders=frozenset({"local"}))


@pytest.mark.small
@pytest.mark.parametrize("additions", [
    [], "local", {"files": "a"}, {"folders": [3]}, {"globs": []}, {"files": ["../x"]},
])
def test_malformed_additions_are_refused(additions):
    with pytest.raises(ReleaseManifestError):
        parse_release_manifest(_text(install_additions=additions))
