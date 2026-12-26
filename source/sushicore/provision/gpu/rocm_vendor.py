# rocm_vendor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""AMD's answers to the toolkit vendor contract: the newest ROCm SDK tarball whose family covers
every AMD card, from AMD's tarball listing."""

from __future__ import annotations

import shutil
import typing
from pathlib import Path

from ..dependency_home import DEFAULT_HOME, DependencyHome
from ..host import current_host
from .amd_hardware import AmdHardware, query_hardware, served_hardware
from .rocm_package import RocmPackage
from .rocm_selection import select_package
from .rocm_tarball_index import RocmIndexError, RocmTarballIndex
from .rocm_toolkit import built_targets
from .rocm_toolkit_installer import RocmTarballInstaller, is_rocm_root

#: Where AMD's own packages install ROCm.
K_SYSTEM_ROOT = Path("/opt/rocm")

#: The variable that names a ROCm root to AMD's tools and to SushiRuntime's locator.
K_ROOT_VARIABLE = "ROCM_PATH"


@typing.final
class RocmVendor:
    """Chooses and installs ROCm releases on one platform.

    Args:
        hardware: Returns the AMD cards, or None without AMD's driver.
        index: AMD's tarball listing.
        installer: Downloads and unpacks tarballs.
        home: The home whose root holds the tarballs when *installer* is omitted; the deprecated
            default home when omitted.
        platform: The platform's name in AMD's listing, ``linux`` or ``windows``.
        built: Returns the ISAs the toolkit at a root builds kernels for.
    """

    def __init__(self,
                 hardware: typing.Callable[[], AmdHardware | None] = query_hardware,
                 index: RocmTarballIndex | None = None,
                 installer: RocmTarballInstaller | None = None, *,
                 home: DependencyHome = DEFAULT_HOME, platform: str = "linux",
                 built: typing.Callable[[Path], frozenset[str]] = built_targets) -> None:
        """Store the collaborators, defaulting to the real ones."""
        self._hardware = hardware
        self._index = index or RocmTarballIndex()
        self._installer = installer or RocmTarballInstaller(home=home)
        self._platform = platform
        self._built = built

    @property
    def name(self) -> str:
        """Return ``ROCm``."""
        return "ROCm"

    @property
    def root_variable(self) -> str:
        """Return ``ROCM_PATH``, which SushiRuntime's locator reads first."""
        return K_ROOT_VARIABLE

    @property
    def override_variable(self) -> str:
        """Return the variable that names a ROCm release in place of the choice."""
        return "SUSHISYSTEMS_ROCM_RELEASE"

    @property
    def platform_key(self) -> str:
        """Return the platform's name in AMD's listing."""
        return self._platform

    @property
    def toolkits_dir(self) -> Path:
        """Return ``<home>/rocm``."""
        return self._installer.base_dir

    def query_hardware(self) -> AmdHardware | None:
        """Return the AMD cards."""
        return self._hardware()

    def hardware_for(self, architectures: typing.Sequence[str]) -> AmdHardware | None:
        """Return what a release has to serve: *architectures*, or every card when it is empty."""
        return served_hardware(architectures, self._hardware())

    def choose(self, hardware: AmdHardware, console: typing.Any) -> str | None:
        """Return the tarball for the cards, naming on *console* those its family leaves out."""
        chosen = select_package(hardware, self._index.packages(self.platform_key))
        if chosen is None:
            return None
        left_out = [target for target in hardware.targets if not chosen.builds_for(target)]
        if left_out:
            console.warn(f"AMD publishes no ROCm for these cards together; {chosen.label} is the "
                         f"one of {hardware.targets[0]}, without libraries for "
                         f"{', '.join(left_out)}.")
        return chosen.label

    def resolve_override(self, text: str, hardware: AmdHardware) -> str:
        """Return the tarball *text* names: a release or its prefix, such as ``7.12``, with an
        optional family, such as ``7.12.0-gfx110X-all``. Without a family, the one
        *hardware* needs is taken."""
        version_text, _, family = text.partition("-")
        try:
            wanted = tuple(int(part) for part in version_text.split("."))
        except ValueError as error:
            raise RocmIndexError(f"{text} is not a ROCm release") from error
        matching = [p for p in self._index.packages(self.platform_key)
                    if p.version[:len(wanted)] == wanted and (not family or p.family == family)]
        chosen = select_package(hardware, matching)
        if chosen is None and family and matching:
            chosen = matching[0]
        if chosen is None:
            raise RocmIndexError(f"AMD publishes no ROCm tarball for these cards matching {text}")
        return chosen.label

    def is_installed(self, label: str) -> bool:
        """Report whether the release is unpacked."""
        return self._installer.is_installed(label)

    def root_of(self, label: str) -> Path:
        """Return ``<home>/rocm/<label>``."""
        return self._installer.root_of(label)

    def install(self, label: str, console: typing.Any) -> Path:
        """Download and unpack the tarball labelled *label*, announcing it on *console*."""
        return self._installer.install(self._package(label), console)

    def discard_downloads(self) -> None:
        """Delete tarballs left by an install that did not finish."""
        self._installer.discard_downloads()

    def is_toolkit_root(self, root: Path) -> bool:
        """Report whether *root* holds the HIP runtime headers."""
        return is_rocm_root(root)

    def serves(self, root: Path, hardware: AmdHardware) -> bool:
        """Report whether the toolkit has the device library of every card."""
        return frozenset(hardware.targets) <= self._built(root)

    def find_system_toolkit(self) -> Path | None:
        """Return ``/opt/rocm`` when AMD's packages installed ROCm there."""
        if (shutil.which("hipcc") or shutil.which("rocminfo")) and current_host().searches_system_prefixes:
            return K_SYSTEM_ROOT if is_rocm_root(K_SYSTEM_ROOT) else None
        return None

    def _package(self, label: str) -> RocmPackage:
        """Return the published tarball labelled *label*."""
        for package in self._index.packages(self.platform_key):
            if package.label == label:
                return package
        raise RocmIndexError(f"AMD no longer lists the ROCm tarball {label}")

