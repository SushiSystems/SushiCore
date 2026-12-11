# test_writer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a written release manifest reads back as the manifest given."""

import pytest

from sushicore.release_manifest.file_digest import FileDigest
from sushicore.release_manifest.install_additions import InstallAdditions
from sushicore.release_manifest.manifest import ReleaseManifest
from sushicore.release_manifest.reader import parse_release_manifest, read_release_manifest
from sushicore.release_manifest.writer import render_release_manifest, write_release_manifest

K_MANIFEST = ReleaseManifest("sushiengine", "0.1.0", "windows-x64", {"sushiblas": "0.3.1"},
                             (FileDigest("a.txt", "cd" * 32, 4),), "c2ln")


@pytest.mark.small
def test_the_rendered_text_reads_back_as_the_same_manifest():
    assert parse_release_manifest(render_release_manifest(K_MANIFEST)) == K_MANIFEST


@pytest.mark.medium
def test_the_file_is_written_whole_and_no_partial_file_is_left(tmp_path):
    path = tmp_path / "sushi-release.json"

    write_release_manifest(path, K_MANIFEST)

    assert read_release_manifest(path) == K_MANIFEST
    assert [entry.name for entry in tmp_path.iterdir()] == ["sushi-release.json"]


@pytest.mark.small
def test_additions_read_back_as_the_ones_written():
    added = ReleaseManifest("sushiengine", "0.1.0", "windows-x64", {}, (), "c2ln",
                            InstallAdditions(files=frozenset({"sushi-licence.jwt"}),
                                             folders=frozenset({"local"})))

    assert parse_release_manifest(render_release_manifest(added)) == added
