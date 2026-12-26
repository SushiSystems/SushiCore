# test_kernel_targets.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks which GPU architectures a build compiles for and the line that carries them."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from sushicore.devices import (
    DeviceLevel, DeviceSelection, KernelTargets, MakerToolkit, SelectedDevice, TargetArchitecture,
    TargetFormatError, read_targets, targets_of,
)
from sushicore.devices.device_toolkits_memory import InMemoryDeviceToolkits

from .sample_devices import ARC, GEFORCE, PROCESSOR, PROCESSOR_GPU, RADEON, shared

pytestmark = pytest.mark.small

K_CUDA = MakerToolkit("CUDA", Path("cuda"))
K_ROCM = MakerToolkit("ROCm", Path("rocm"))
K_BOTH = InMemoryDeviceToolkits(nvidia=K_CUDA, amd=K_ROCM)


def test_the_cards_of_two_makers_are_both_compiled_for():
    """Check a machine with a GeForce and a Radeon."""
    assert targets_of(shared(GEFORCE, RADEON, PROCESSOR), K_BOTH) == KernelTargets(
        {"nvidia": ("sm_86",), "amd": ("gfx1200",)})


def test_a_gpu_that_is_off_is_not_compiled_for():
    """Check that the level decides, and not that the GPU is there."""
    selection = DeviceSelection((SelectedDevice(GEFORCE, DeviceLevel.BUILD),
                                 SelectedDevice(PROCESSOR_GPU, DeviceLevel.OFF)))
    assert targets_of(selection, K_BOTH) == KernelTargets({"nvidia": ("sm_86",)})


def test_a_card_of_another_machine_is_compiled_for():
    """Check an architecture a person added that no device here has."""
    selection = DeviceSelection((), (TargetArchitecture("amd", "gfx1200"),))
    assert targets_of(selection, K_BOTH) == KernelTargets({"amd": ("gfx1200",)})


def test_a_gpu_without_its_toolkit_is_left_out():
    """Check that the other maker is still served and that the missing one is named."""
    toolkits = InMemoryDeviceToolkits(nvidia=K_CUDA, amd=MakerToolkit("ROCm"))
    assert targets_of(shared(GEFORCE, RADEON), toolkits) == KernelTargets(
        {"nvidia": ("sm_86",)}, {"amd": ("gfx1200",)})


def test_a_toolkit_that_serves_one_card_of_two_compiles_for_that_one():
    """Check that a card newer than the toolkit does not take the kernels of the other away."""

    class OldRocm:
        """Serves the GPU inside the processor alone."""

        def toolkit_of(self, maker: str, architectures: Sequence[str]) -> MakerToolkit:
            """Return the toolkit, with its folder where it serves every one of *architectures*."""
            return K_ROCM if set(architectures) == {"gfx1036"} else MakerToolkit("ROCm")

    assert targets_of(shared(RADEON, PROCESSOR_GPU), OldRocm()) == KernelTargets(
        {"amd": ("gfx1036",)}, {"amd": ("gfx1200",)})


def test_a_maker_whose_driver_is_enough_has_no_target():
    """Check that an Intel card, which runs the portable kernels, is not named."""
    assert targets_of(shared(ARC), K_BOTH) == KernelTargets()


@pytest.mark.parametrize(("targets", "text"), [
    (KernelTargets(), "none"),
    (KernelTargets({"nvidia": ("sm_86",)}), "nvidia:sm_86"),
    (KernelTargets({"nvidia": ("sm_61", "sm_86"), "amd": ("gfx1200",)}),
     "amd:gfx1200;nvidia:sm_61,sm_86"),
])
def test_the_text_and_its_targets_go_both_ways(targets, text):
    """Check that a nested build reads what the build above wrote."""
    assert targets.text() == text
    assert read_targets(text) == targets


def test_each_maker_that_is_left_out_has_one_line():
    """Check that the person learns which GPU has no kernels, and hears nothing when all have."""
    left_out = KernelTargets({"nvidia": ("sm_86",)}, {"amd": ("gfx1200", "gfx1036")})
    assert [("gfx1036, gfx1200 (amd)" in line) for line in left_out.warnings()] == [True]
    assert KernelTargets({"nvidia": ("sm_86",)}).warnings() == ()


def test_the_order_of_the_cards_changes_no_text():
    """Check that a package that is right stays in use."""
    assert KernelTargets({"nvidia": ("sm_86", "sm_61"), "amd": ("gfx1200",)}).text() == (
        KernelTargets({"amd": ("gfx1200",), "nvidia": ("sm_61", "sm_86")}).text())


@pytest.mark.parametrize("text", ["", "nvidia", "nvidia:", ":sm_86", "nvidia:sm_86,", "amd:a;amd:b"])
def test_any_other_text_is_refused(text):
    """Check that a wrong value stops the build and never means a build without a GPU."""
    with pytest.raises(TargetFormatError, match="names no GPU architectures"):
        read_targets(text)
