# test_device_rows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the inventory says of each GPU."""

from dataclasses import replace
from pathlib import Path

import pytest

from sushicore.devices import (
    AutomaticRule, DeviceSelection, MakerToolkit, TargetArchitecture,
)
from sushicore.devices.device_toolkits_memory import InMemoryDeviceToolkits
from sushicore.provision.device_rows import device_rows

from tests.devices.sample_devices import ARC, DESK, GEFORCE, PROCESSOR, RADEON, shared

pytestmark = pytest.mark.small

K_TOOLKITS = InMemoryDeviceToolkits(
    nvidia=MakerToolkit("the CUDA toolkit", Path("cuda")),
    amd=MakerToolkit("ROCm", None, "a download of about 5 GB"))


def _rows(selection: DeviceSelection, command: str = "sx devices") -> list[tuple[str, str, str]]:
    """Return the name, the status and the detail of each row."""
    return [(name, status, detail)
            for name, status, _owner, detail in device_rows(selection, K_TOOLKITS, command)]


def test_each_gpu_says_its_level_what_it_needs_and_how_to_change_it():
    """A desk machine has a card that is ready, one that is not and a GPU nobody asked for."""
    assert _rows(AutomaticRule().select(DESK)) == [
        ("NVIDIA GeForce RTX 3080", "OK", "share; the CUDA toolkit in cuda"),
        ("AMD Radeon(TM) RX 9060 XT", "MISSING",
         "share; needs ROCm, a download of about 5 GB; `sx devices 9060 off` leaves it out"),
        ("AMD Radeon(TM) Graphics", "NOT NEEDED",
         "off, inside the processor; `sx devices integrated share` adds it")]


def test_a_program_without_the_command_names_none():
    """A hint would send the person to a command that does not exist."""
    details = [detail for _name, _status, detail in _rows(AutomaticRule().select(DESK), "")]
    assert details == ["share; the CUDA toolkit in cuda",
                       "share; needs ROCm, a download of about 5 GB", "off, inside the processor"]


def test_a_maker_without_a_toolkit_is_ready():
    """The driver of such a GPU runs the image every build holds."""
    assert _rows(shared(ARC)) == [(ARC.name, "OK", "share; its driver is all it needs")]


def test_two_cards_of_one_name_are_told_apart():
    """The table keeps one row for each name."""
    twin = replace(GEFORCE, uuid="2" * 32, pci="0000:07:00.0")
    assert [name for name, _status, _detail in _rows(shared(GEFORCE, twin))] == [
        f"{GEFORCE.name} (0000:01:00.0)", f"{GEFORCE.name} (0000:07:00.0)"]


def test_an_architecture_without_a_card_needs_its_toolkit_too():
    """Kernels are compiled for it, so the compiler has to have the parts."""
    selection = replace(shared(PROCESSOR), targets=(TargetArchitecture("amd", "gfx1200"),))
    assert _rows(selection) == [
        ("gfx1200", "MISSING", "build, for a card that is not here; needs ROCm, a download of "
                               "about 5 GB; `sx devices gfx1200 auto` leaves it out")]


@pytest.mark.parametrize("selection", [DeviceSelection(()), shared(PROCESSOR)])
def test_a_machine_without_a_gpu_misses_nothing(selection):
    """One row says so, and it is no fault."""
    assert [(name, status) for name, status, _detail in _rows(selection)] == [("GPU", "NOT NEEDED")]


def test_a_name_in_brackets_is_no_markup():
    """`lspci` names cards in brackets, which a terminal would take for a style."""
    odd = replace(RADEON, name="Navi 33 [bold]")
    assert _rows(shared(odd))[0][0] == "Navi 33 \\[bold]"


def test_a_toolkit_that_does_not_serve_the_gpu_is_named_beside_the_missing_one():
    """The person sees why the one they installed is not enough."""
    toolkits = InMemoryDeviceToolkits(
        nvidia=MakerToolkit("the CUDA toolkit", None, unfit_folder=Path("old")))
    (_name, status, _owner, detail), = device_rows(shared(GEFORCE), toolkits, "")
    assert (status, detail) == (
        "MISSING", "share; needs the CUDA toolkit and not the one in old")
