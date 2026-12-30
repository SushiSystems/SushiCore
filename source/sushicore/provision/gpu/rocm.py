# rocm.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The ROCm backend: setup installs the release this machine's AMD cards need.

The reasoning is in docs/design/GPU_TOOLKIT_SELECTION/README.md.
"""

from __future__ import annotations

import typing

from ...devices import DeviceSource, FirstSource
from ..toolchains.sycl_toolchain import SearchFolders
from .adapter_devices import AdapterDevices
from .amd_hardware import AmdHardware, query_hardware
from .amd_opencl_hardware import query_opencl_hardware
from .amd_topology_devices import AmdTopologyDevices
from .backend import GpuBackendSpec, PlatformLocator, ToolkitInstall
from .chosen_toolkit_locator import ChosenToolkitLocator
from .machine_readings import MachineReadings
from .opencl_devices import OpenClDevices
from .rocm_device_libraries import RocmDeviceLibraries
from .rocm_vendor import K_ROOT_VARIABLE, RocmVendor
from .toolkit_environment import ToolkitEnvironment
from .toolkit_offer import ToolkitOffer
from .toolkit_vendor import ToolkitVendor

#: Each platform AMD publishes tarballs for, with what reads the cards there.
K_HARDWARE: dict[str, typing.Callable[[], AmdHardware | None]] = {
    "linux": query_hardware,
    "windows": query_opencl_hardware,
}

#: The variable sushisycl++ finds AMD's clang, linker and device libraries by.
K_SUSHISYCL_TOOLS = "SY_AMD_TOOLS"


def _adapter_definitions(install: ToolkitInstall) -> dict[str, str]:
    """Name the ROCm install directory to the Unified Runtime HIP adapter build."""
    return {"UR_HIP_ROCM_DIR": str(install.root)}


def _environment(install: ToolkitInstall) -> ToolkitEnvironment:
    """Name the toolkit to a build and its HIP runtime, which the adapter loads, to a program.

    SushiSYCL's compiler reads AMD's LLVM through a variable of its own.
    """
    variables = {K_ROOT_VARIABLE: str(install.root),
                 K_SUSHISYCL_TOOLS: str(install.root / "lib" / "llvm")}
    return ToolkitEnvironment(variables, SearchFolders(
        (str(install.root / "bin"),), (str(install.root / "lib"),)))


def _devices(machine: MachineReadings) -> FirstSource:
    """Ask the driver for the GPUs, and the display adapters where it is missing."""
    adapters = AdapterDevices("amd", machine.adapters)
    driver: DeviceSource = (AmdTopologyDevices(adapters) if machine.platform == "linux"
                            else OpenClDevices("amd", machine.opencl_gpus))
    return FirstSource((driver, adapters))


def rocm_spec(vendor: ToolkitVendor | None = None, *,
              process_environment: typing.MutableMapping[str, str] | None = None) -> GpuBackendSpec:
    """Return the ROCm backend spec.

    Args:
        vendor: Answers the vendor questions on every platform; a :class:`RocmVendor` of each
            when None.
        process_environment: The variables of this process the locator reads and writes;
            :data:`os.environ` when None.
    """
    vendors = {platform: vendor or RocmVendor(hardware, platform=platform)
               for platform, hardware in K_HARDWARE.items()}
    chosen = {platform: ChosenToolkitLocator(answers, process_environment=process_environment)
              for platform, answers in vendors.items()}
    return GpuBackendSpec(
        vendor="rocm",
        probe_vendor="amd",
        locator=PlatformLocator("ROCm", chosen),
        adapter_option="UR_BUILD_ADAPTER_HIP",
        adapter_definitions=_adapter_definitions,
        adapter_target="ur_adapter_hip",
        adapter_binaries=("ur_adapter_hip", "umf"),
        toolchain_parts=(RocmDeviceLibraries(),),
        environment=_environment,
        devices=_devices,
        toolkit=ToolkitOffer("ROCm", tuple(K_HARDWARE), "a download of about 5 GB"),
        any_machine="gfx1200",
    )


ROCM = rocm_spec()
