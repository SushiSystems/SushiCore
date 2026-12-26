# level_zero.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The Level Zero backend: Intel's GPU compute stack, located on Linux."""

from __future__ import annotations

import ctypes.util
import pathlib
import typing

from ...devices import FirstSource
from .adapter_devices import AdapterDevices
from .backend import GpuBackendSpec, PlatformLocator, ToolkitInstall
from .machine_readings import MachineReadings
from .opencl_devices import OpenClDevices
from .toolkit_offer import ToolkitOffer

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig

# Fallback directories checked when ctypes.util.find_library finds nothing.
_ZE_LOADER_LIB_DIRS = (
    "/usr/lib/x86_64-linux-gnu",
    "/usr/lib64",
    "/usr/lib",
)
_ZE_LOADER_GLOB = "libze_loader.so*"


def _find_ze_loader(find_library: typing.Callable[[str], str | None],
                    lib_dirs: typing.Iterable[str]) -> pathlib.Path | None:
    """Return the directory holding libze_loader, or None when it is absent.

    Args:
        find_library: Answers the path of a library by name, as :func:`ctypes.util.find_library`.
        lib_dirs: The directories searched when *find_library* finds nothing.
    """
    found = find_library("ze_loader")
    if found:
        path = pathlib.PurePosixPath(found)
        return pathlib.Path(str(path.parent)) if path.is_absolute() else pathlib.Path("/usr/lib")
    for directory in lib_dirs:
        if next(pathlib.Path(directory).glob(_ZE_LOADER_GLOB), None) is not None:
            return pathlib.Path(directory)
    return None


@typing.final
class LinuxLevelZeroLocator:
    """Finds the Level Zero loader, which the distribution's packages bring.

    Args:
        find_library: The path of a library by name; :func:`ctypes.util.find_library` when None.
        lib_dirs: The directories searched when the lookup finds nothing; the well-known ones when None.
    """

    def __init__(self, *, find_library: typing.Callable[[str], str | None] | None = None,
                 lib_dirs: typing.Iterable[str] | None = None) -> None:
        """Store the collaborators, defaulting to the real ones."""
        self._find_library = find_library or ctypes.util.find_library
        self._lib_dirs = tuple(_ZE_LOADER_LIB_DIRS if lib_dirs is None else lib_dirs)

    def locate(self, cfg: "ProvisionConfig") -> ToolkitInstall | None:
        """Return the directory holding the Level Zero loader, or None."""
        directory = _find_ze_loader(self._find_library, self._lib_dirs)
        if directory is None:
            return None
        return ToolkitInstall(root=directory, version=None)

    def locate_for(self, cfg: "ProvisionConfig",
                   architectures: typing.Sequence[str]) -> ToolkitInstall | None:
        """Return what :meth:`locate` does; the loader serves every Intel GPU."""
        return self.locate(cfg)

    def provision(self, cfg: "ProvisionConfig", dry_run: bool, console: typing.Any,
                  architectures: typing.Sequence[str] = ()) -> bool:
        """Report whether the loader is there; the spec's Linux packages install it."""
        if dry_run or self.locate(cfg) is not None:
            return True
        console.warn("The Level Zero loader is not installed; the build uses the CPU path.")
        return False


def _devices(machine: MachineReadings) -> FirstSource:
    """Ask the OpenCL driver for the GPUs, and the display adapters where it is missing."""
    return FirstSource((OpenClDevices("intel", machine.opencl_gpus),
                        AdapterDevices("intel", machine.adapters)))


LEVEL_ZERO = GpuBackendSpec(
    vendor="level_zero",
    probe_vendor="intel",
    locator=PlatformLocator("Level Zero", {
        "linux": LinuxLevelZeroLocator(),
    }),
    adapter_option="UR_BUILD_ADAPTER_L0",
    adapter_definitions=lambda install: {},
    adapter_target="ur_adapter_level_zero",
    adapter_binaries=("ur_adapter_level_zero", "umf"),
    linux_packages=("libze1", "libze-intel-gpu1", "intel-opencl-icd"),
    devices=_devices,
    toolkit=ToolkitOffer("Level Zero and Intel's OpenCL driver", ("linux",)),
)
