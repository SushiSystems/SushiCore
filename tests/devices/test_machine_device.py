# test_machine_device.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests when two descriptions are one device."""

from __future__ import annotations

from dataclasses import replace

import pytest

from sushicore.devices import DeviceKind

from .sample_devices import GEFORCE, PROCESSOR, RADEON

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("other", "same"), [
    (replace(GEFORCE, pci="0000:09:00.0", name="renamed by a driver"), True),
    (replace(GEFORCE, uuid="22222222222233334444555555555555"), False),
    (replace(GEFORCE, uuid=""), True),
    (replace(GEFORCE, uuid="", pci="0000:09:00.0"), False),
    (replace(GEFORCE, uuid="", pci=""), True),
    (replace(GEFORCE, uuid="", pci="", architecture=""), True),
    (replace(GEFORCE, uuid="", pci="", architecture="sm_89"), False),
    (replace(GEFORCE, kind=DeviceKind.INTEGRATED), True),
    (replace(RADEON, pci=GEFORCE.pci), False),
    (PROCESSOR, False),
], ids=["another slot", "another id", "no id, the same slot", "no id, another slot",
        "neither id nor slot", "chosen before its driver came", "another architecture",
        "a driver that sees another kind", "another maker in the slot", "a processor"])
def test_the_strongest_id_both_have_decides(other, same):
    """Compares the UUID, then the address, then the name."""
    assert GEFORCE.is_same(other) is same


def test_a_processor_is_the_same_whatever_a_driver_calls_it():
    """Keeps the choice for a processor where two drivers spell its name in their own way."""
    assert PROCESSOR.is_same(replace(PROCESSOR, name="cpu-znver4"))
