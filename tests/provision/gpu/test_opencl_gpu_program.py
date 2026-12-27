# test_opencl_gpu_program.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the program that asks the OpenCL drivers."""

from __future__ import annotations

import struct

import pytest

from sushicore.provision.gpu.opencl_gpu_program import list_gpus

from ..opencl_fakes import OpenClDouble

pytestmark = pytest.mark.small

#: The numbers the OpenCL headers give what the program asks of a device.
K_NAME, K_COMPUTE_UNITS, K_VENDOR_ID, K_MEMORY, K_SHARES_MEMORY = 0x102B, 0x1002, 0x1001, 0x101F, 0x1035
K_PCI, K_AMD_TOPOLOGY, K_AMD_BOARD = 0x410F, 0x4037, 0x4038

K_GEFORCE = {K_NAME: b"RTX 3080 Ti\0", K_COMPUTE_UNITS: struct.pack("<I", 80),
             K_VENDOR_ID: struct.pack("<I", 0x10DE), K_MEMORY: struct.pack("<Q", 12 << 30),
             K_SHARES_MEMORY: struct.pack("<I", 0), K_PCI: struct.pack("<4I", 1, 0x21, 3, 1)}
K_RADEON = {K_NAME: b"gfx1036\0", K_COMPUTE_UNITS: struct.pack("<I", 1),
            K_VENDOR_ID: struct.pack("<I", 0x1002), K_MEMORY: struct.pack("<Q", 12 << 30),
            K_SHARES_MEMORY: struct.pack("<I", 1), K_AMD_BOARD: b"AMD Radeon(TM) Graphics\0",
            K_AMD_TOPOLOGY: struct.pack("<I17x3B", 1, 0x11, 0, 0)}
K_SILENT = {K_NAME: b"gfx1100\0"}


def test_the_gpus_of_every_platform_are_listed():
    """Goes on past a platform that has a processor alone, and counts it."""
    library = OpenClDouble([[K_GEFORCE], [], [K_SILENT, K_RADEON]])

    assert [(gpu["name"], gpu["compute_units"], gpu["platform"]) for gpu in list_gpus(library)] == [
        ("RTX 3080 Ti", 80, 0), ("gfx1100", 0, 2), ("gfx1036", 1, 2)]


@pytest.mark.parametrize(("gpu", "stated"), [
    (K_GEFORCE, (0x10DE, "", 12 << 30, False, "0001:21:03.1")),
    (K_RADEON, (0x1002, "AMD Radeon(TM) Graphics", 12 << 30, True, "0000:11:00.0")),
    (K_SILENT, (0, "", 0, False, "")),
], ids=["standard address", "address and name of AMD", "nothing"])
def test_what_a_driver_states_is_read(gpu, stated):
    """Reads both forms of an address, and leaves empty what the driver does not know."""
    (found,) = list_gpus(OpenClDouble([[gpu]]))
    assert tuple(found[key] for key in (
        "vendor_id", "board_name", "memory_bytes", "shares_memory", "pci")) == stated


def test_a_machine_without_a_platform_lists_nothing():
    """Asks for no device then."""
    assert list(list_gpus(OpenClDouble([]))) == []
