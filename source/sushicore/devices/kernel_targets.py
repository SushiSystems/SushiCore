# kernel_targets.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Says which GPU architectures a build compiles kernels for, and writes them as one line."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import final

from .device_selection import DeviceSelection
from .device_toolkits import DeviceToolkits
from .errors import TargetFormatError

#: The text of a build that compiles for no GPU; the empty text says that nobody decided.
K_NO_TARGET = "none"


@final
@dataclass(frozen=True, slots=True)
class KernelTargets:
    """The GPU architectures of one build, by maker.

    Args:
        architectures: Those that are compiled for, such as ``{"nvidia": ("sm_86",)}``; no maker
            has an empty tuple.
        left_out: Those a device or a person asks for and no toolkit here compiles for.
    """

    architectures: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    left_out: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    def text(self) -> str:
        """Return ``amd:gfx1200;nvidia:sm_61,sm_86``, or ``none``; the same targets give one text."""
        makers = [f"{maker}:{','.join(sorted(names))}"
                  for maker, names in sorted(self.architectures.items())]
        return ";".join(makers) or K_NO_TARGET

    def warnings(self) -> tuple[str, ...]:
        """Return one line for each maker whose GPUs this build leaves out."""
        return tuple(f"No kernels are compiled for {', '.join(sorted(names))} ({maker}): no toolkit "
                     "here serves them. The setup command installs one, and the devices command "
                     "turns such a GPU off." for maker, names in sorted(self.left_out.items()))


def read_targets(text: str) -> KernelTargets:
    """Return the targets :meth:`KernelTargets.text` wrote as *text*.

    Raises:
        TargetFormatError: *text* is none of its texts.
    """
    if text == K_NO_TARGET:
        return KernelTargets()
    found: dict[str, tuple[str, ...]] = {}
    for part in text.split(";"):
        maker, _, names = part.partition(":")
        listed = tuple(names.split(","))
        if not maker or not all(listed) or maker in found:
            raise TargetFormatError(f"'{text}' names no GPU architectures; one text is "
                                    "'nvidia:sm_86;amd:gfx1200'.")
        found[maker] = listed
    return KernelTargets(found)


def targets_of(selection: DeviceSelection, toolkits: DeviceToolkits) -> KernelTargets:
    """Return what a build compiles for: the GPUs at ``build`` or above that a toolkit here serves.

    A maker whose driver is enough has no part in it, since its GPUs run the portable kernels.
    """
    served: dict[str, tuple[str, ...]] = {}
    left_out: dict[str, tuple[str, ...]] = {}
    for maker in selection.makers():
        for architecture in selection.architectures(maker):
            toolkit = toolkits.toolkit_of(maker, (architecture,))
            if toolkit is not None:
                group = left_out if toolkit.folder is None else served
                group[maker] = (*group.get(maker, ()), architecture)
    return KernelTargets(served, left_out)
