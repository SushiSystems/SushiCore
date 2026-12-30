# processor_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The processor stage of an install run: the OpenCL driver that makes it a SYCL device."""

from __future__ import annotations

import functools
from collections.abc import Callable
from pathlib import Path
from typing import final

from rich.markup import escape

from ..devices import DeviceLevel
from .download_verifier import DEFAULT_VERIFIER_SLOT
from .fragments import IDependencySource
from .home import toolchains_dir
from .install_context import InstallContext
from .inventory_row import K_MISSING, K_NOT_NEEDED, K_OK, InventoryRow
from .licence_consent import Licence, is_accepted
from .opencl_processors import OpenClProcessor, read_opencl_processors
from .packages import downloader
from .processor_driver import K_LAYOUTS, K_PROCESSOR_DRIVER
from .processor_driver_installer import (
    K_DRIVER_PACKAGES, ProcessorDriverError, install_processor_driver)
from .processor_driver_state import ProcessorDriverState, read_processor_driver_state
from .provision_console import ProvisionConsole
from .toolchains.oneapi import K_ONEAPI_LICENCE, ONEAPI

#: What the user accepts for the driver, and for the oneTBB packages under it.
K_DRIVER_LICENCES = (
    K_ONEAPI_LICENCE,
    Licence("Intel Simplified Software License",
            "https://www.intel.com/content/dam/develop/external/us/en/documents/pdf/"
            "intel-simplified-software-license.pdf"),
)


def declares_processor_driver(source: IDependencySource, platform: str) -> bool:
    """Return whether the fragments of *source* pin the driver for *platform*."""
    return platform in K_LAYOUTS and K_PROCESSOR_DRIVER in source.downloads(platform)


@final
class ProcessorStage:
    """The processor's part of an install run, for a module whose fragments pin the driver.

    Args:
        source: The fragments of the run.
        console: The console the stage prints through.
        read_processors: Lists the processors the machine's OpenCL drivers report; asked once.
        fetch: Downloads an address into a file; the download transport when None.
    """

    reads_devices = False

    def __init__(self, source: IDependencySource, console: ProvisionConsole, *,
                 read_processors: Callable[[], tuple[OpenClProcessor, ...]] = (
                     read_opencl_processors),
                 fetch: Callable[[str, Path], None] | None = None) -> None:
        """Store the collaborators; the machine is not asked yet."""
        self._source = source
        self._console = console
        self._read_processors = functools.cache(read_processors)
        self._fetch = fetch or downloader(console)

    def rows(self, ctx: InstallContext) -> list[InventoryRow]:
        """Return the inventory rows of the driver and its packages; none when it is not pinned."""
        driver = self._driver_row(ctx)
        if driver is None:
            return []
        _, status, owner, _ = driver
        return [driver, *((name, status, owner, f"a package of {K_PROCESSOR_DRIVER}")
                          for name in K_DRIVER_PACKAGES if name != K_PROCESSOR_DRIVER)]

    def _driver_row(self, ctx: InstallContext) -> InventoryRow | None:
        """Return the inventory row of the driver; None when no fragment pins it."""
        if not self._is_declared(ctx):
            return None
        owner = next(dep.owner for dep in self._source.all() if dep.name == K_PROCESSOR_DRIVER)
        if self._is_off(ctx):
            return (K_PROCESSOR_DRIVER, K_NOT_NEEDED, owner, "the processor is off")
        if not ctx.selection.opencl_processor:
            return (K_PROCESSOR_DRIVER, K_NOT_NEEDED, owner,
                    "the toolchain runs on the processor without it")
        state = self._state(ctx)
        if state.is_device:
            return (K_PROCESSOR_DRIVER, K_OK, owner, escape(state.describe()))
        return (K_PROCESSOR_DRIVER, K_MISSING, owner, f"{state.describe()}; {self._size(ctx)}")

    def licences(self, ctx: InstallContext) -> list[Licence]:
        """Return the licences the packages this stage downloads for *ctx* need."""
        return list(K_DRIVER_LICENCES) if self._is_wanted(ctx) else []

    def provision(self, ctx: InstallContext) -> None:
        """Download the driver when the processor has none; a failure warns and the run goes on."""
        if not self._is_wanted(ctx):
            self._refresh(ctx)
            return
        if ctx.dry_run:
            self._console.info("(dry-run) would download Intel's OpenCL driver for the processor, "
                               f"{self._size(ctx)}")
            return
        if not all(is_accepted(ctx.consent, licence) for licence in K_DRIVER_LICENCES):
            self._fail(ctx, "its licences were not accepted: "
                       + ", ".join(licence.link for licence in K_DRIVER_LICENCES))
            return
        self._console.info("Downloading Intel's OpenCL driver for the processor, "
                           f"{self._size(ctx)} ...")
        try:
            driver = install_processor_driver(
                toolchains_dir(home=ctx.home), K_LAYOUTS[ctx.cfg.platform],
                ctx.verifier or DEFAULT_VERIFIER_SLOT.current(), self._fetch)
        except ProcessorDriverError as error:
            self._fail(ctx, str(error))
            return
        self._console.success(f"OpenCL driver of the processor installed: {driver.root}")

    def _is_declared(self, ctx: InstallContext) -> bool:
        """Return whether a fragment pins the driver for the platform of *ctx*."""
        return declares_processor_driver(self._source, ctx.cfg.platform)

    @staticmethod
    def _is_off(ctx: InstallContext) -> bool:
        """Return whether a person turned the processor off."""
        return any(not entry.device.kind.is_gpu and entry.level is DeviceLevel.OFF
                   for entry in ctx.devices.devices)

    def _is_wanted(self, ctx: InstallContext) -> bool:
        """Return whether the run downloads the driver; the oneAPI toolchain brings its own."""
        return (self._is_declared(ctx) and not self._is_off(ctx)
                and ctx.selection.opencl_processor
                and not ctx.selection.includes(ONEAPI.key)
                and not self._state(ctx).is_device)

    def _state(self, ctx: InstallContext) -> ProcessorDriverState:
        """Return the drivers of the machine."""
        return read_processor_driver_state(ctx.cfg.platform, ctx.home, self._read_processors)

    def _refresh(self, ctx: InstallContext) -> None:
        """Write the settings of a driver fetched before anew."""
        if ctx.dry_run or not self._is_declared(ctx) or self._is_off(ctx):
            return
        fetched = self._state(ctx).fetched
        if fetched is None:
            return
        try:
            K_LAYOUTS[ctx.cfg.platform].configure(fetched)
        except OSError as error:
            self._fail(ctx, f"{fetched.root} could not be written: {error}")

    def _size(self, ctx: InstallContext) -> str:
        """Return what the download costs and where it comes from."""
        return f"about {K_LAYOUTS[ctx.cfg.platform].megabytes} MB from PyPI"

    def _fail(self, ctx: InstallContext, reason: str) -> None:
        """Say that the processor stays no SYCL device, and why."""
        message = f"The OpenCL driver of the processor was not installed: {reason}"
        self._console.error(message)
        ctx.warnings.append(message)
