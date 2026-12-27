# test_opencl_library.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what is read of an OpenCL library."""

from __future__ import annotations

import struct

import pytest

from sushicore.provision.gpu.opencl_library import (
    device_bytes, device_number, device_text, list_devices, list_platforms, platform_name)

from ..opencl_fakes import K_CPU, OpenClDouble

pytestmark = pytest.mark.small

#: Two questions of the double's device, and one it does not know.
K_NAME, K_UNITS, K_UNASKED = 0x102B, 0x1002, 0x9999


def test_the_devices_of_each_platform_are_listed_under_it():
    """Gives a platform without a device of the kind an empty list."""
    library = OpenClDouble([[], [{K_NAME: b"Ryzen\0"}]], K_CPU)

    platforms = list_platforms(library)

    assert [len(list_devices(library, platform, K_CPU)) for platform in platforms] == [0, 1]
    assert [platform_name(library, platform) for platform in platforms] == [
        "platform 1", "platform 2"]


def test_what_a_driver_does_not_know_is_empty():
    """Gives an empty text, no bytes and 0, and reads a number as little-endian."""
    library = OpenClDouble([[{K_NAME: b" Ryzen \0", K_UNITS: struct.pack("<I", 258)}]], K_CPU)
    (platform,) = list_platforms(library)
    (device,) = list_devices(library, platform, K_CPU)

    assert (device_text(library, device, K_NAME), device_number(library, device, K_UNITS, 4)) == (
        "Ryzen", 258)
    assert (device_text(library, device, K_UNASKED), device_bytes(library, device, K_UNASKED, 4),
            device_number(library, device, K_UNASKED, 4)) == ("", b"", 0)
