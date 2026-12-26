# test_portable_executable.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the import table of an image built by hand."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from sushicore.hardware_report.errors import KitError
from sushicore.hardware_report.kit.portable_executable import imported_libraries

from .windows_image import image_importing


@pytest.mark.small
def test_the_libraries_are_read_in_their_order():
    """Returns every name of the table."""
    assert imported_libraries(image_importing(["b.dll", "KERNEL32.dll"])) == ["b.dll", "KERNEL32.dll"]


@pytest.mark.small
@pytest.mark.parametrize("image", [b"", b"\x7fELF" + bytes(80), image_importing(["a.dll"])[:0x210]])
def test_bytes_that_are_no_whole_image_are_refused(image):
    """Raises for an empty file, another format and a file cut short."""
    with pytest.raises(KitError, match="not a readable Windows program"):
        imported_libraries(image)


@pytest.mark.medium
@pytest.mark.skipif(sys.platform != "win32", reason="needs a program Windows built")
def test_a_real_program_is_read():
    """Finds the library every Windows program starts with in the running Python."""
    names = {name.lower() for name in imported_libraries(Path(sys.executable).read_bytes())}
    assert "kernel32.dll" in names
