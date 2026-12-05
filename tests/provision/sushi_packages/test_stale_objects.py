# test_stale_objects.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the guard that cleans a tree built against other package digests."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.sushi_packages.built_digests import MemoryDigestRecord
from sushicore.provision.sushi_packages.package import Package
from sushicore.provision.sushi_packages.package_builder import MemoryRun
from sushicore.provision.sushi_packages.package_error import PackageError
from sushicore.provision.sushi_packages.package_set import PackageSet, ResolvedPackage
from sushicore.provision.sushi_packages.stale_objects import StaleObjectGuard

K_ENV = {"PATH": "/bin"}


def _packages(digest: str) -> PackageSet:
    """Return a set of one log package at *digest*."""
    return PackageSet((ResolvedPackage(Package("sushilog", digest, Path("log"), {}), None,
                                       built=False),))


@pytest.fixture
def tree(tmp_path):
    """Return a configured build tree."""
    (tmp_path / "CMakeCache.txt").write_text("", encoding="utf-8")
    return tmp_path


@pytest.mark.medium
def test_a_tree_built_against_the_same_digests_is_left_alone(tree):
    """Check that no clean runs when the record matches."""
    record = MemoryDigestRecord({tree: {"sushilog": "a1"}})
    run = MemoryRun()
    assert StaleObjectGuard(record, run).prepare(tree, _packages("a1"), K_ENV) is False
    assert run.calls == []


@pytest.mark.medium
def test_a_moved_link_runs_the_clean_target_then_records_the_new_digests(tree):
    """Check the clean command, its folder and environment, and the new record."""
    record = MemoryDigestRecord({tree: {"sushilog": "a1"}})
    run = MemoryRun(codes=(0,))
    assert StaleObjectGuard(record, run, cmake="cm").prepare(tree, _packages("b2"), K_ENV)
    assert run.calls == [(["cm", "--build", str(tree), "--target", "clean"], tree, K_ENV)]
    assert record.read(tree) == {"sushilog": "b2"}


@pytest.mark.medium
def test_a_configured_tree_without_a_record_is_cleaned(tree):
    """Check that a tree built before the record existed counts as built against others."""
    run = MemoryRun(codes=(0,))
    assert StaleObjectGuard(MemoryDigestRecord(), run).prepare(tree, _packages("a1"), K_ENV)
    assert len(run.calls) == 1


@pytest.mark.medium
def test_an_unconfigured_tree_is_only_recorded(tmp_path):
    """Check that a tree with no cache holds no object, so nothing runs."""
    record = MemoryDigestRecord()
    run = MemoryRun()
    assert StaleObjectGuard(record, run).prepare(tmp_path, _packages("a1"), K_ENV) is False
    assert (run.calls, record.read(tmp_path)) == ([], {"sushilog": "a1"})


@pytest.mark.medium
def test_a_failed_clean_raises_and_keeps_the_old_record(tree):
    """Check that the next build cleans again after a failed clean."""
    record = MemoryDigestRecord({tree: {"sushilog": "a1"}})
    with pytest.raises(PackageError, match="exit 2"):
        StaleObjectGuard(record, MemoryRun(codes=(2,))).prepare(tree, _packages("b2"), K_ENV)
    assert record.read(tree) == {"sushilog": "a1"}
