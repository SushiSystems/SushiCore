# processor_driver_linux.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Points an OpenCL loader of Linux at the driver of the processor."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import final

from .gpu.toolkit_environment import ToolkitEnvironment
from .processor_driver_layout import ProcessorDriver
from .toolchains.sycl_toolchain import SearchFolders

#: Where the distribution's packages register their OpenCL drivers.
K_SYSTEM_VENDORS = Path("/etc/OpenCL/vendors")

#: The variable that names the folder a loader reads in place of the system's.
K_VENDORS_VARIABLE = "OCL_ICD_VENDORS"

#: The folder of registrations below the root of the driver.
K_VENDORS_FOLDER = "vendors"

K_REGISTRATION = "sushi_intel_cpu.icd"


@final
class LinuxProcessorDriverLayout:
    """Keeps a folder of registrations: the driver's own and a copy of each of the system's.

    Args:
        system_vendors: The folder the system's registrations are copied from.
    """

    library = "libintelocl.so"
    threading_library = "libtbb.so.12"
    megabytes = 235

    def __init__(self, system_vendors: Path = K_SYSTEM_VENDORS) -> None:
        """Store the system's folder."""
        self._system_vendors = system_vendors

    def configure(self, driver: ProcessorDriver) -> None:
        """Write the folder of registrations anew, so a driver the system gained is in it."""
        folder = driver.root / K_VENDORS_FOLDER
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        for registration in sorted(self._system_vendors.glob("*.icd")):
            shutil.copyfile(registration, folder / registration.name)
        (folder / K_REGISTRATION).write_text(f"{driver.library}\n", encoding="utf-8")

    def environment(self, driver: ProcessorDriver) -> ToolkitEnvironment:
        """Return the variable that names the registrations, and the folders of the libraries."""
        return ToolkitEnvironment({K_VENDORS_VARIABLE: str(driver.root / K_VENDORS_FOLDER)},
                                  SearchFolders(libraries=driver.folders()))
