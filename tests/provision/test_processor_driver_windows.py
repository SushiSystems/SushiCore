# test_processor_driver_windows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests pointing the OpenCL loader of Windows at the driver."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.processor_driver_layout import ProcessorDriver
from sushicore.provision.processor_driver_windows import WindowsProcessorDriverLayout


def _driver(root: Path) -> ProcessorDriver:
    """Return a driver at *root* whose oneTBB lies in a folder of its own."""
    return ProcessorDriver(root, root / "intelocl64.dll", root / "threads" / "tbb12.dll")


@pytest.mark.medium
@pytest.mark.parametrize(("held", "kept"), [
    (None, []),
    (b"# CL_CONFIG_TBB_DLL_PATH [string] -\r\nCL_CONFIG_TBB_DLL_PATH =\r\nOTHER = \xae\r\n",
     [b"# CL_CONFIG_TBB_DLL_PATH [string] -", b"OTHER = \xae"]),
], ids=["no settings file", "the vendor's file"])
def test_the_settings_file_names_the_folder_of_onetbb_once(tmp_path, held, kept):
    """Keeps every other line and every byte of it, and gives the same file when run again."""
    settings = tmp_path / "cl.cfg"
    if held is not None:
        settings.write_bytes(held)
    layout = WindowsProcessorDriverLayout()

    layout.configure(_driver(tmp_path))
    layout.configure(_driver(tmp_path))

    named = f"CL_CONFIG_TBB_DLL_PATH = {tmp_path / 'threads'}".encode()
    assert settings.read_bytes().splitlines() == [*kept, named]


@pytest.mark.small
def test_a_program_gets_the_driver_and_its_folders():
    """Names the library itself, which needs no entry in the registry."""
    root = Path("driver")
    stated = WindowsProcessorDriverLayout().environment(_driver(root))
    assert stated.variables == {"OCL_ICD_FILENAMES": str(root / "intelocl64.dll")}
    assert stated.folders.programs == (str(root), str(root / "threads"))
