# test_relation_text.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the line one dependency is written as."""

from __future__ import annotations

import pytest

from sushicore.map.relation_text import line_of, relation_line

from .sample_repository import evidence_of


pytestmark = pytest.mark.small


@pytest.mark.parametrize(("source", "target", "words", "where"), [
    ("modules/scene", "modules/core", "1 includes, public", "modules/scene/include/scene/node.hpp:1"),
    ("modules/audio", "modules/core", "no includes, private", "modules/audio/CMakeLists.txt:1"),
    ("app", "modules/core", "1 includes, not declared", "app/main.cpp:2"),
])
def test_relation_line_tells_the_includes_the_declaration_and_the_line(source, target, words, where):
    """Points at the first include, or at the CMake line when nothing is included."""
    analysis = evidence_of().analysis
    (relation,) = [one for one in analysis.dependencies(source) if one.target == target]
    assert str(line_of(relation)) == where
    line = relation_line(relation, target, analysis.repository)
    assert line.split(maxsplit=1)[0] == "core" and words in line and line.endswith(where)
