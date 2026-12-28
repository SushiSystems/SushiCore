# test_machine_probe.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which probe reads which operating system."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.collect.machine_probe import PlainMachineProbe, current_probe


@pytest.mark.small
@pytest.mark.parametrize(("system", "name"), [
    ("win32", "WindowsMachineProbe"), ("linux", "LinuxMachineProbe"), ("darwin", "PlainMachineProbe"),
])
def test_each_system_has_its_probe(system, name):
    """Falls back to what Python knows for a system without one."""
    assert type(current_probe(system)).__name__ == name


@pytest.mark.medium
def test_the_plain_probe_names_the_system():
    """Returns a machine even where nothing else can be read."""
    assert PlainMachineProbe().read().system
