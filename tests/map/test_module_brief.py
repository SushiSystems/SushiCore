# test_module_brief.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what is told about one module before it is changed."""

from __future__ import annotations

import pytest

from sushicore.map.module_brief import brief_lines, brief_payload
from sushicore.map.problem_finder import find_problems

from .sample_repository import evidence_of


pytestmark = pytest.mark.small


def _brief(directory: str) -> dict:
    """Returns the brief of a module of the two-tier sample."""
    evidence = evidence_of()
    return brief_payload(evidence, evidence.repository.modules[directory], find_problems(evidence))


def test_brief_payload_places_a_module_between_its_users_and_its_needs():
    """Names who uses core, what core uses, its page and the file others include."""
    brief = _brief("modules/core")
    assert [end["directory"] for end in brief["used_by"]] == [
        "app", "modules/scene", "modules/audio"
    ]
    assert brief["depends_on"] == []
    assert brief["readme"] == "modules/core/README.md"
    assert brief["entry_files"] == [{"path": "modules/core/include/core/id.hpp", "users": 2}]


def test_brief_payload_keeps_only_the_findings_that_name_the_module():
    """Lists the unused link of audio for audio and not for scene."""
    rules = [finding["rule"] for finding in _brief("modules/audio")["findings"]]
    assert "unused-dependency" in rules
    assert "unused-dependency" not in [
        finding["rule"] for finding in _brief("modules/scene")["findings"]
    ]


def test_brief_lines_writes_each_end_with_the_line_that_makes_it():
    """Writes a user with its include count and first include."""
    assert "    app  1 includes  app/main.cpp:2" in list(brief_lines(_brief("modules/core")))
