# test_admission.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which entries a path falls under through their `Source` cells."""

from __future__ import annotations

import datetime

import pytest

from sushicore.backlog import Entry, entries_on
from sushicore.backlog.admission import covers

pytestmark = pytest.mark.small

K_DAY = datetime.date(2026, 11, 1)


def _work(ident: str, source: str = "`src/step.cpp`", origin: str = "") -> Entry:
    """Returns an open entry on *source*."""
    return Entry(ident, "P2", "open", f"Fix {ident}", "it passes", "", source, origin, K_DAY)


@pytest.mark.parametrize(
    ("source", "path", "expected"),
    [
        ("`src/step.cpp`", "src/step.cpp", True),
        ("`src/physics`", "src/physics/step.cpp", True),
        ("`src/physics/`", "src/physics/step.cpp", True),
        ("`src/phys`", "src/physics/step.cpp", False),
        ("`src/step.cpp` §2", "src/step.cpp", True),
        ("", "src/step.cpp", False),
    ],
)
def test_covers_matches_the_path_or_a_folder_holding_it(source, path, expected):
    """A Source names a path when it is that path or one of its folders, never a name prefix."""
    assert covers(source, path) is expected


def test_entries_on_keeps_every_origin_whose_source_covers_a_path():
    """`entries_on` reads the Source of an own entry and one of the toolchain alike."""
    toolchain = _work("B-3", origin="toolchain")
    found = entries_on([_work("B-1"), _work("B-2", "`src/other.cpp`"), toolchain], ["src/step.cpp"])
    assert [entry.ident for entry in found] == ["B-1", "B-3"]
