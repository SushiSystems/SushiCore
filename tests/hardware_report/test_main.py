# test_main.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the hardware report runs as a module."""

from __future__ import annotations

import pytest

from sushicore.hardware_report import __main__ as entry

pytestmark = pytest.mark.small


def test_main_runs_the_commands_that_need_no_benchmarks(monkeypatch):
    """Builds the application with the module's own invocation and no suite, and calls it."""
    seen: dict = {}

    def create(**arguments):
        """Records the arguments and returns an application that records being run."""
        seen.update(arguments)
        return lambda: seen.update(ran=True)

    monkeypatch.setattr(entry, "create_report_app", create)
    entry.main()
    assert seen == {"invocation": "python -m sushicore.hardware_report", "ran": True}
