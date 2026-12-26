# chosen_toolkit_locator.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Locates and provisions any vendor's toolkit by the release its hardware needs.

The flow is the same for every vendor: read the cards, reuse the release recorded for them or
choose one, install it under the user's home, and name its root in the vendor's variable. The
vendor answers each step; this class owns only the order. The reasoning is in
docs/design/GPU_TOOLKIT_SELECTION/README.md.
"""

from __future__ import annotations

import os
import pathlib
import typing

from ..user_environment import UserEnvironment, read_user_variable, write_user_variable
from .backend import ToolkitInstall
from .gpu_hardware import GpuHardware
from .toolkit_choice import ToolkitChoice
from .toolkit_choice_file import ToolkitChoiceFile
from .toolkit_vendor import ToolkitSourceError, ToolkitVendor

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig


@typing.final
class ChosenToolkitLocator:
    """A :class:`ToolkitLocator` whose release is chosen from the hardware.

    Args:
        vendor: Answers every vendor-specific question.
        choices: The record of the last choice; ``<toolkits_dir>/choice.json`` when None.
        environment: The user's persistent variables; the platform's default when None.
        process_environment: The variables of this process, read for the root and the
            override and written with the root; :data:`os.environ` when None.
    """

    def __init__(self, vendor: ToolkitVendor, choices: ToolkitChoiceFile | None = None,
                 environment: UserEnvironment | None = None,
                 process_environment: typing.MutableMapping[str, str] | None = None) -> None:
        """Store the vendor and where the choice and the root variable are kept."""
        self._vendor = vendor
        self._choices = choices
        self._environment = environment
        self._process = os.environ if process_environment is None else process_environment

    def locate(self, cfg: "ProvisionConfig") -> ToolkitInstall | None:
        """Return the toolkit the root variable names, in this process or the user's
        variables, else one installed by other means."""
        variable = self._vendor.root_variable
        for raw in (self._process.get(variable, ""),
                    read_user_variable(variable, self._environment) or ""):
            if raw and self._vendor.is_toolkit_root(pathlib.Path(os.path.normpath(raw))):
                return ToolkitInstall(root=pathlib.Path(os.path.normpath(raw)), version=None)
        found = self._vendor.find_system_toolkit()
        return ToolkitInstall(root=found, version=None) if found is not None else None

    def locate_for(self, cfg: "ProvisionConfig",
                   architectures: typing.Sequence[str]) -> ToolkitInstall | None:
        """Return the toolkit :meth:`locate` finds when it serves *architectures*, else None.

        The release a setup chose for them counts even where no release serves all of them. A
        toolkit of the user's own does not count while the override asks for a release.
        """
        found = self.locate(cfg)
        if found is None or (self._override() and not self._is_ours(found)):
            return None
        hardware = self._vendor.hardware_for(architectures)
        if hardware is None or self._vendor.serves(found.root, hardware):
            return found
        chosen = self._recorded_release(hardware)
        return found if chosen and self._vendor.root_of(chosen) == found.root else None

    def provision(self, cfg: "ProvisionConfig", dry_run: bool, console: typing.Any,
                  architectures: typing.Sequence[str] = ()) -> bool:
        """Install the release *architectures* need and point the root variable at it.

        A toolkit the user installed stays in use when it serves them. Returns False when the
        machine is left with none that serves them, for want of a driver, a network or a fitting
        release; the reason is reported.
        """
        name = self._vendor.name
        hardware = self._vendor.hardware_for(architectures)
        if hardware is None:
            console.warn(f"The driver reported no card; the {name} toolkit is not installed "
                         "and the build uses the CPU path.")
            return False
        if self._keeps_own(cfg, hardware, console):
            return True
        console.info(f"{name} is chosen for {hardware.describe()}.")
        if dry_run:
            console.info(f"(dry-run) would choose the {name} release for this hardware and "
                         f"install it under {self._vendor.toolkits_dir}.")
            return True
        try:
            root = self._provide(hardware, console)
        except ToolkitSourceError as error:
            self._vendor.discard_downloads()
            return self._falls_back(cfg, hardware, str(error), console)
        if root is None:
            return False
        variable = self._vendor.root_variable
        self._process[variable] = str(root)
        write_user_variable(variable, str(root), self._environment)
        console.success(f"{name} toolkit at {root}; {variable} points to it.")
        return True

    def _keeps_own(self, cfg: "ProvisionConfig", hardware: GpuHardware,
                   console: typing.Any) -> bool:
        """Report whether a toolkit the user installed stays in use, and say why or why not."""
        found = self.locate(cfg)
        if found is None or self._override() or self._is_ours(found):
            return False
        name = self._vendor.name
        if self._vendor.serves(found.root, hardware):
            console.info(f"The {name} toolkit at {found.root} serves {hardware.describe()} and "
                         "stays in use.")
            return True
        console.info(f"The {name} toolkit at {found.root} does not serve {hardware.describe()}.")
        return False

    def _is_ours(self, install: ToolkitInstall) -> bool:
        """Report whether a setup installed the toolkit, below the vendor's own folder."""
        return install.root.absolute().is_relative_to(self._vendor.toolkits_dir.absolute())

    def _override(self) -> str:
        """Return the release the override variable asks for; empty when it asks for none."""
        return self._process.get(self._vendor.override_variable, "").strip()

    def _provide(self, hardware: GpuHardware, console: typing.Any) -> pathlib.Path | None:
        """Return the root of the release to use, installing it when needed."""
        vendor = self._vendor
        override = self._override()
        if override:
            label = vendor.resolve_override(override, hardware)
            console.info(f"{vendor.override_variable} asks for {vendor.name} {label}.")
            return self._install(label, console)
        recorded = self._recorded_release(hardware)
        if recorded is not None:
            console.info(f"{vendor.name} {recorded} was chosen for this hardware before.")
            return vendor.root_of(recorded)
        label = vendor.choose(hardware, console)
        if label is None:
            vendor.discard_downloads()
            console.warn(f"No published {vendor.name} release fits {hardware.describe()}; "
                         f"update the driver, or set {vendor.override_variable}. The build "
                         "uses the CPU path.")
            return None
        console.info(f"{vendor.name} {label} is the newest release that fits every card here.")
        root = self._install(label, console)
        self._choice_file().write(ToolkitChoice(hardware.fingerprint(), vendor.platform_key, label))
        return root

    def _recorded_release(self, hardware: GpuHardware) -> str | None:
        """Return the release chosen for *hardware* before when it is still in place."""
        recorded = self._choice_file().read()
        if (recorded is not None and recorded.fingerprint == hardware.fingerprint()
                and recorded.platform == self._vendor.platform_key
                and self._vendor.is_installed(recorded.release)):
            return recorded.release
        return None

    def _choice_file(self) -> ToolkitChoiceFile:
        """Return the record of the last choice."""
        return self._choices or ToolkitChoiceFile(self._vendor.toolkits_dir / "choice.json")

    def _install(self, label: str, console: typing.Any) -> pathlib.Path:
        """Install the release labelled *label* unless it is in place, and return its root."""
        vendor = self._vendor
        if vendor.is_installed(label):
            return vendor.root_of(label)
        console.info(f"Installing {vendor.name} {label} under {vendor.root_of(label)}.")
        return vendor.install(label, console)

    def _falls_back(self, cfg: "ProvisionConfig", hardware: GpuHardware, reason: str,
                    console: typing.Any) -> bool:
        """Say why no release was installed and what the build uses instead; return whether that
        serves *hardware*."""
        existing = self.locate(cfg)
        fallback = (f"the toolkit at {existing.root} stays in use" if existing is not None
                    else "the build uses the CPU path")
        console.warn(f"{self._vendor.name} toolkit not installed: {reason}; {fallback}.")
        return existing is not None and self._vendor.serves(existing.root, hardware)
