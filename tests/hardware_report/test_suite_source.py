# test_suite_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the report commands ask of a project's benchmarks."""

from __future__ import annotations

import inspect

import pytest

from sushicore.hardware_report.suite_source import SuiteSource

pytestmark = pytest.mark.small


def test_a_source_states_a_suite_its_files_and_a_folder():
    """Keeps the interface at the questions the commands ask."""
    asked = {name for name, member in inspect.getmembers(SuiteSource, inspect.isfunction)
             if not name.startswith("_")}
    assert asked == {"suite", "plugins", "notices", "folder"}
