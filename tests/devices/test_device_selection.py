# test_device_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what setup and a build read off a selection."""

from __future__ import annotations

import pytest

from sushicore.devices import (
    DeviceLevel, DeviceSelection, SelectedDevice, TargetArchitecture,
)

from .sample_devices import GEFORCE, PROCESSOR, PROCESSOR_GPU, RADEON

pytestmark = pytest.mark.small

K_SELECTION = DeviceSelection((
    SelectedDevice(GEFORCE, DeviceLevel.SHARE, is_main=True), SelectedDevice(RADEON, DeviceLevel.BUILD),
    SelectedDevice(PROCESSOR_GPU, DeviceLevel.OFF), SelectedDevice(PROCESSOR, DeviceLevel.USE),
), (TargetArchitecture("amd", "gfx1103"),))


def test_a_level_asks_for_the_devices_at_it_or_above():
    """Lists the devices of each level."""
    assert K_SELECTION.at_least(DeviceLevel.BUILD) == (GEFORCE, RADEON, PROCESSOR)
    assert K_SELECTION.at_least(DeviceLevel.USE) == (GEFORCE, PROCESSOR)
    assert K_SELECTION.at_least(DeviceLevel.SHARE) == (GEFORCE,)


def test_kernels_are_compiled_for_the_devices_and_the_targets():
    """Leaves out the device that is off, and counts the processor under no maker."""
    assert K_SELECTION.makers() == ("amd", "nvidia")
    assert K_SELECTION.architectures("amd") == ("gfx1103", "gfx1200")
    assert K_SELECTION.architectures("nvidia") == ("sm_86",)
    assert K_SELECTION.architectures("intel") == ()


def test_the_main_device_is_the_marked_one():
    """Returns None where no device computes."""
    assert K_SELECTION.main() is GEFORCE
    assert DeviceSelection(()).main() is None


def test_a_target_is_compiled_for_beside_what_the_selection_holds():
    """Adds a maker without a device here, and a target that is there already stays one."""
    wider = K_SELECTION.also_for((TargetArchitecture("amd", "gfx1103"),
                                  TargetArchitecture("nvidia", "sm_75")))
    assert wider.architectures("nvidia") == ("sm_75", "sm_86")
    assert wider.targets.count(TargetArchitecture("amd", "gfx1103")) == 1
    assert DeviceSelection(()).also_for((TargetArchitecture("amd", "gfx1200"),)).makers() == ("amd",)
