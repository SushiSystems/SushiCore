# test_windows_machine.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what is taken from the answers of Windows, and what is left out of them."""

from __future__ import annotations

import json

import pytest

from sushicore.hardware_report.collect.windows_machine import WindowsMachineProbe
from sushicore.hardware_report.record.model import Cache, DisplayAdapter

pytestmark = pytest.mark.small

K_ANSWER = {
    "processor": [{"Name": "Acme One   ", "Manufacturer": "AuthenticAcme", "NumberOfCores": 6,
                   "NumberOfLogicalProcessors": 12, "MaxClockSpeed": 4700}],
    "cache": [{"Level": 3, "InstalledSize": 384}, {"Level": 4, "InstalledSize": 6144},
              {"Level": 4, "InstalledSize": 1024}],
    "memory": [{"Capacity": 1 << 34, "ConfiguredClockSpeed": 5200},
               {"Capacity": 1 << 34, "ConfiguredClockSpeed": 4800}],
    "adapter": [{"Name": "Alpha", "DriverVersion": "32.0",
                 "PNPDeviceID": r"PCI\VEN_10DE&DEV_2208&SUBSYS_1&REV_A1\4&SERIAL&0"}],
    "battery": [{"BatteryStatus": 1}],
}


def _machine(answer: object):
    """Returns the machine read from *answer*, on a processor with AVX2 alone."""
    text = answer if isinstance(answer, str) else json.dumps(answer)
    return WindowsMachineProbe(lambda script: text, lambda number: number == 40, "AMD64", "10.0").read()


def test_the_processor_is_read():
    """Holds the counts, the clock and the instruction sets."""
    processor = _machine(K_ANSWER).processor
    assert (processor.name, processor.cores, processor.threads, processor.features) == (
        "Acme One", 6, 12, ("avx2",))


def test_the_parts_of_a_cache_level_are_added_up():
    """Numbers the levels from one."""
    assert _machine(K_ANSWER).processor.caches == (Cache(1, 384 << 10), Cache(2, 7168 << 10))


def test_the_memory_runs_at_its_slowest_module():
    """Adds the modules and takes the lowest speed."""
    machine = _machine(K_ANSWER)
    assert (machine.memory_bytes, machine.memory_mhz, machine.memory_modules) == (1 << 35, 4800, 2)


def test_an_adapter_keeps_its_maker_and_model_alone():
    """Leaves the serial part of the hardware path out."""
    assert _machine(K_ANSWER).adapters == (DisplayAdapter("Alpha", "10de", "2208", "32.0"),)


@pytest.mark.parametrize(("batteries", "state"), [
    ([{"BatteryStatus": 1}], True), ([{"BatteryStatus": 2}], False), ([], None),
])
def test_the_power_source_is_read(batteries, state):
    """Tells a battery in use from one that is charged and from none."""
    assert _machine({**K_ANSWER, "battery": batteries}).on_battery is state


def test_a_machine_that_answers_nothing_is_left_empty():
    """Returns a machine, since the measurements are worth more than its description."""
    machine = _machine("no json")
    assert (machine.system, machine.processor.name, machine.adapters) == ("Windows", "", ())
