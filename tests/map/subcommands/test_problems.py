# test_problems.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `map problems`."""

from __future__ import annotations

import json

import pytest

from ..command_sample import run_map


pytestmark = pytest.mark.small

K_ACCEPTING = {"tools/accepted_findings.toml": (
    'format_version = 1\n[[accepted]]\nrule = "unused-dependency"\n'
    'names = ["modules/audio", "modules/core"]\nreason = "audio is being written"\n'
)}


def test_problems_prints_each_section_with_its_count():
    """Prints the findings with their counts, and the unused link itself."""
    code, text = run_map("problems")
    assert code == 0
    assert "Declared in CMake, but nothing includes it: 1" in text
    assert "audio -> core" in text


@pytest.mark.parametrize(("changed", "expected"), [
    ({}, 1), ({"modules/audio/include/audio/clip.hpp": "#include <core/id.hpp>\n"}, 0), (K_ACCEPTING, 0),
], ids=["a violation", "waste alone", "an accepted violation"])
def test_problems_with_check_fails_on_an_open_violation_alone(changed, expected):
    """Ends with status 1 for the unused link, unless it is gone or accepted."""
    assert run_map("problems", "--check", changed=changed)[0] == expected


def test_problems_as_json_can_be_read_by_a_program():
    """Prints one JSON document with the asked rule alone."""
    code, text = run_map("problems", "--rule", "unused-dependency", "--json")
    payload = json.loads(text)
    assert code == 0 and [rule["name"] for rule in payload["rules"]] == ["unused-dependency"]
    assert payload["findings"][0]["modules"] == ["modules/audio", "modules/core"]


def test_problems_of_one_module_leaves_the_others_out():
    """Prints nothing about audio when asked about scene."""
    code, text = run_map("problems", "scene")
    assert code == 0 and "audio" not in text


def test_problems_with_an_unknown_rule_ends_with_status_one():
    """Names the rule that does not exist."""
    code, text = run_map("problems", "--rule", "nope")
    assert code == 1 and "no rule is called `nope`" in text
