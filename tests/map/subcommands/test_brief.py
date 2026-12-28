# test_brief.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests `map brief`."""

from __future__ import annotations

import json

import pytest

from ..command_sample import run_map


pytestmark = pytest.mark.small

def test_brief_as_json_places_the_module():
    """Prints the users of a module as data."""
    code, text = run_map("brief", "scene", "--json")
    assert code == 0 and [end["directory"] for end in json.loads(text)["used_by"]] == ["app"]
