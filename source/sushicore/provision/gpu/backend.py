# backend.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The GPU backend contract: what a locator answers, what a spec declares."""

from __future__ import annotations

import dataclasses
import typing

from ...devices import DeviceSource
from ..install_location import ToolkitFinder, ToolkitInstall
from ..licence_consent import Licence
from .gpu_hardware import GpuHardware
from .machine_readings import MachineReadings
from .toolchain_part import ToolchainPart
from .toolkit_environment import ToolkitEnvironment
from .toolkit_offer import ToolkitOffer

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig

__all__ = [
    "GpuBackendSpec",
    "NotProvided",
    "PlatformLocator",
    "ToolkitInstall",
    "ToolkitLocator",
]


@typing.runtime_checkable
class ToolkitLocator(ToolkitFinder, typing.Protocol):
    """Finds and, when possible, provisions one vendor's toolkit."""

    def locate_for(self, cfg: "ProvisionConfig",
                   architectures: typing.Sequence[str]) -> ToolkitInstall | None:
        """Return the toolkit that serves *architectures*, or None when one has to be installed.

        Args:
            architectures: What kernels are compiled for; empty means every card of the machine.
        """
        ...

    def provision(self, cfg: "ProvisionConfig", dry_run: bool, console: typing.Any,
                  architectures: typing.Sequence[str] = ()) -> bool:
        """Install or report on the toolkit through *console*.

        Returns False when the machine is left without a toolkit that serves *architectures*. A
        platform its maker provides none for is no failure.

        Args:
            architectures: What kernels are compiled for; empty means every card of the machine.
        """
        ...


@typing.final
class NotProvided:
    """A locator for a backend that has no answer on the current platform.

    Args:
        backend: The backend's vendor name, for the console message.
        platform: The platform name, for the console message.
    """

    def __init__(self, backend: str, platform: str) -> None:
        """Store the backend and platform names used in the report message."""
        self._backend = backend
        self._platform = platform

    def locate(self, cfg: "ProvisionConfig") -> ToolkitInstall | None:
        """Return None; this backend is never found on this platform."""
        return None

    def locate_for(self, cfg: "ProvisionConfig",
                   architectures: typing.Sequence[str]) -> ToolkitInstall | None:
        """Return None; this backend is never found on this platform."""
        return None

    def provision(self, cfg: "ProvisionConfig", dry_run: bool, console: typing.Any,
                  architectures: typing.Sequence[str] = ()) -> bool:
        """Report that the backend is not provided here. Always succeeds."""
        console.info(f"{self._backend} is not provided on {self._platform}.")
        return True


@typing.final
class PlatformLocator:
    """Dispatches to a per-platform locator, falling back to :class:`NotProvided`.

    Args:
        backend: The backend's vendor name, used to build the fallback.
        locators: Platform name to locator, keyed by ``cfg.platform``'s values
            (``"windows"``, ``"linux"``, ``"darwin"``); an absent key falls back to
            :class:`NotProvided`.
    """

    def __init__(self, backend: str, locators: dict[str, ToolkitLocator]) -> None:
        """Store the backend name and the per-platform locator map."""
        self._backend = backend
        self._locators = dict(locators)

    def _for(self, cfg: "ProvisionConfig") -> ToolkitLocator:
        """Return the locator for cfg's platform, or a NotProvided fallback."""
        platform = cfg.platform
        found = self._locators.get(platform)
        if found is not None:
            return found
        return NotProvided(self._backend, platform)

    def locate(self, cfg: "ProvisionConfig") -> ToolkitInstall | None:
        """Locate through the locator registered for cfg's platform."""
        return self._for(cfg).locate(cfg)

    def locate_for(self, cfg: "ProvisionConfig",
                   architectures: typing.Sequence[str]) -> ToolkitInstall | None:
        """Ask the locator registered for cfg's platform."""
        return self._for(cfg).locate_for(cfg, architectures)

    def provision(self, cfg: "ProvisionConfig", dry_run: bool, console: typing.Any,
                  architectures: typing.Sequence[str] = ()) -> bool:
        """Provision through the locator registered for cfg's platform."""
        return self._for(cfg).provision(cfg, dry_run, console, architectures)


@typing.final
@dataclasses.dataclass(frozen=True)
class GpuBackendSpec:
    """One vendor's complete answer to the GPU backend contract.

    Args:
        vendor: The backend's own name, e.g. ``"cuda"``.
        probe_vendor: The maker of the GPUs, as a device names it, e.g. ``"nvidia"``.
        locator: Finds and provisions the toolkit for this vendor.
        adapter_option: The Unified Runtime CMake option that builds this adapter.
        adapter_binaries: Base names of the adapter binaries, without platform prefix or suffix.
        toolchain_parts: What the vendor's kernels need inside the compiler's own folder.
        environment: What a build and a program need of the toolkit; ``None`` when nothing.
        linux_packages: The driver's packages on Linux, by their names in apt.
        licence: What the user accepts before the toolkit is installed; ``None`` when nothing.
        devices: Returns what lists the maker's GPUs, from the readings of the machine.
        toolkit: What a setup installs for the maker; ``None`` where its driver is enough.
        any_machine: The architecture a toolkit has to serve for a build that runs on every GPU of
            the maker; empty where the maker needs no toolkit for one.
    """

    vendor: str
    probe_vendor: str
    locator: ToolkitLocator
    adapter_option: str
    adapter_definitions: typing.Callable[[ToolkitInstall], dict[str, str]]
    adapter_target: str
    adapter_binaries: tuple[str, ...]
    adapter_patches: tuple[str, ...] = ()
    toolchain_parts: tuple[ToolchainPart, ...] = ()
    environment: typing.Callable[[ToolkitInstall], ToolkitEnvironment] | None = None
    linux_packages: tuple[str, ...] = ()
    licence: Licence | None = None
    devices: typing.Callable[[MachineReadings], DeviceSource] | None = None
    toolkit: ToolkitOffer | None = None
    any_machine: str = ""
