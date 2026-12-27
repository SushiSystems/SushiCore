# test_processor_driver_linux.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests pointing an OpenCL loader of Linux at the driver."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.processor_driver_layout import ProcessorDriver
from sushicore.provision.processor_driver_linux import LinuxProcessorDriverLayout


def _driver(root: Path) -> ProcessorDriver:
    """Return a driver at *root*."""
    return ProcessorDriver(root, root / "lib" / "libintelocl.so", root / "lib" / "libtbb.so.12")


@pytest.mark.medium
def test_the_registrations_hold_the_driver_and_those_of_the_system(tmp_path):
    """Follows the system: a registration it dropped since the last run is gone."""
    system, root = tmp_path / "system", tmp_path / "driver"
    system.mkdir()
    root.mkdir()
    (system / "old.icd").write_text("libold.so\n", encoding="utf-8")
    layout = LinuxProcessorDriverLayout(system)
    layout.configure(_driver(root))
    (system / "old.icd").unlink()
    (system / "nvidia.icd").write_text("libnvidia-opencl.so.1\n", encoding="utf-8")

    layout.configure(_driver(root))

    held = {path.name: path.read_text(encoding="utf-8") for path in (root / "vendors").iterdir()}
    assert held == {"nvidia.icd": "libnvidia-opencl.so.1\n",
                    "sushi_intel_cpu.icd": f"{root / 'lib' / 'libintelocl.so'}\n"}


@pytest.mark.small
def test_a_program_gets_the_registrations_and_the_library_folder():
    """Names a folder, which every OpenCL loader of Linux reads."""
    root = Path("driver")
    stated = LinuxProcessorDriverLayout().environment(_driver(root))
    assert stated.variables == {"OCL_ICD_VENDORS": str(root / "vendors")}
    assert stated.folders.libraries == (str(root / "lib"),)
