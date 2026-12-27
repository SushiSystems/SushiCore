# processor_driver_windows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Points an OpenCL loader of Windows at the driver of the processor."""

from __future__ import annotations

from pathlib import Path
from typing import final

from .gpu.toolkit_environment import ToolkitEnvironment
from .processor_driver_layout import ProcessorDriver
from .toolchains.sycl_toolchain import SearchFolders

#: The settings file the driver reads beside its own library.
K_SETTINGS_FILE = "cl.cfg"

#: The setting that names the folder of oneTBB; the driver reads it from the file alone.
K_THREADING_FOLDER = "CL_CONFIG_TBB_DLL_PATH"

#: The variable whose drivers a loader opens beside the registered ones.
K_DRIVER_FILES = "OCL_ICD_FILENAMES"


def _read(settings: Path) -> list[str]:
    """Return the lines of *settings*, whose bytes a write gives back whatever their encoding."""
    return settings.read_text(encoding="utf-8", errors="surrogateescape").splitlines()


@final
class WindowsProcessorDriverLayout:
    """Names the driver in the environment and oneTBB in the driver's settings file."""

    library = "intelocl64.dll"
    threading_library = "tbb12.dll"
    megabytes = 120

    def configure(self, driver: ProcessorDriver) -> None:
        """Write the folder of oneTBB into the settings file of *driver*."""
        settings = driver.library.with_name(K_SETTINGS_FILE)
        lines = _read(settings) if settings.is_file() else []
        kept = [line for line in lines if line.partition("=")[0].strip() != K_THREADING_FOLDER]
        kept.append(f"{K_THREADING_FOLDER} = {driver.threading_library.parent}")
        settings.write_text("\n".join(kept) + "\n", encoding="utf-8", errors="surrogateescape")

    def environment(self, driver: ProcessorDriver) -> ToolkitEnvironment:
        """Return the variable that names the driver, and its folders."""
        return ToolkitEnvironment({K_DRIVER_FILES: str(driver.library)},
                                  SearchFolders(programs=driver.folders()))
