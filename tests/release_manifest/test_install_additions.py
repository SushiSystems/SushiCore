# test_install_additions.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the files and folders an install may gain after its release was sealed."""

import pytest

from sushicore.release_manifest.errors import ReleaseManifestError
from sushicore.release_manifest.install_additions import InstallAdditions

pytestmark = pytest.mark.small

K_ADDITIONS = InstallAdditions(files=frozenset({"sushi-licence.jwt"}),
                               folders=frozenset({"local", "logs/run"}))


def test_no_additions_cover_nothing():
    assert not InstallAdditions().covers("sushi-licence.jwt")


@pytest.mark.parametrize("path", [
    "sushi-licence.jwt", "local/state.db", "local/cache/a.bin", "logs/run/today.log",
])
def test_additions_cover_a_named_file_and_every_file_below_a_named_folder(path):
    assert K_ADDITIONS.covers(path)


@pytest.mark.parametrize("path", [
    "local", "local.txt", "localdata/a.bin", "logs/other.log", "logs/runner/a.log",
    "bin/sushi-licence.jwt", "sushi-licence.jwt.bak",
])
def test_additions_do_not_cover_a_path_beside_or_above_what_they_name(path):
    assert not K_ADDITIONS.covers(path)


@pytest.mark.parametrize("path", [
    "", "/local", "local/", "a//b", "./local", "local/../bin", "logs/*.log", "log?",
    "[ab]", "local\\a", "C:/local",
])
def test_a_path_that_is_not_exact_and_relative_is_refused(path):
    with pytest.raises(ReleaseManifestError, match="is not an exact relative path"):
        InstallAdditions(folders=frozenset({path}))


def test_a_bare_string_in_place_of_a_set_is_refused():
    with pytest.raises(ReleaseManifestError, match="are a set of paths, not the string"):
        InstallAdditions(files="sushi-licence.jwt")


def test_additions_are_empty_only_when_no_file_and_no_folder_is_named():
    assert InstallAdditions().is_empty()
    assert not InstallAdditions(files=frozenset({"a"})).is_empty()
    assert not InstallAdditions(folders=frozenset({"local"})).is_empty()
