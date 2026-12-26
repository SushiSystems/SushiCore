# test_machine_device_chooser.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests putting the chooser of this machine together."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.command_surface.devices_service import DevicesRequest
from sushicore.machine_device_chooser import machine_device_chooser

pytestmark = pytest.mark.small


def test_a_word_that_is_no_level_is_refused_without_asking_a_driver():
    """Runs the real chooser up to the first reading of the machine."""
    console = RecordingConsole()
    assert machine_device_chooser("sx", console).devices(DevicesRequest("cpu", "fast")) == 1
    assert "fast" in console.texts("error")[0]
