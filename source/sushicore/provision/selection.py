# selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The rule that decides which toolchains a provisioning run installs.

The reasoning is in docs/design/STANDALONE_PROVISIONING/README.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Collection, Mapping, Sequence, final

from .fragments import SHARED_OWNER, IDependencySource
from .toolchain_selection import ToolchainSelection
from .toolchains.registry import DEFAULT_REGISTRY, ToolchainRegistry


@final
@dataclass(frozen=True)
class Component:
    """One heavy component a run can install."""

    key: str
    label: str


#: Key of the component that follows the machine, not a fragment.
GPU_KEY = "gpu"
K_GPU_LABEL = "Toolkit for this machine's GPU, detected automatically"


def components(registry: ToolchainRegistry = DEFAULT_REGISTRY) -> tuple[Component, ...]:
    """Return every component a run can install: the toolchains in order, then the GPU toolkit."""
    return (*(Component(row.name, row.building.description) for row in registry.rows()),
            Component(GPU_KEY, K_GPU_LABEL))


def selection_of(keys: Collection[str]) -> ToolchainSelection:
    """Return the selection that installs the components *keys*."""
    return ToolchainSelection(frozenset(key for key in keys if key != GPU_KEY), GPU_KEY in keys)


def enabled_keys(chosen: ToolchainSelection,
                 registry: ToolchainRegistry = DEFAULT_REGISTRY) -> list[str]:
    """Return the key of every component *chosen* turns on, in table order."""
    named = [name for name in registry.names() if chosen.includes(name)]
    return [*named, GPU_KEY] if chosen.gpu else named


def groups(source: IDependencySource,
           registry: ToolchainRegistry = DEFAULT_REGISTRY) -> dict[str, list[str]]:
    """Return the toolchains modules declare, by capability, in declaration order."""
    known = registry.names()
    found: dict[str, list[str]] = {}
    for dep in source.all():
        if dep.name in known and dep.owner != SHARED_OWNER:
            found.setdefault(dep.provides or dep.name, []).append(dep.name)
    return found


def required_groups(source: IDependencySource,
                    registry: ToolchainRegistry = DEFAULT_REGISTRY) -> dict[str, list[str]]:
    """Return the capabilities of :func:`groups` that hold a required dependency."""
    required = {dep.name for dep in source.all() if dep.required}
    return {capability: members for capability, members in groups(source, registry).items()
            if required.intersection(members)}


def _member_to_install(members: Sequence[str], present: Mapping[str, bool],
                       chosen: str) -> str | None:
    """Return the toolchain of a group a run installs, or None when the machine has enough.

    A build uses *chosen*, so another member of the group does not stand in for it. A group whose
    first member is the choice is satisfied by any member, as one without a choice is.
    """
    if chosen in members and chosen != members[0]:
        return None if present.get(chosen) else chosen
    return None if any(present.get(member) for member in members) else members[0]


def derive(source: IDependencySource, present: Mapping[str, bool], *,
           requested: Sequence[str] = (), gpu: bool = True, chosen: str = "",
           registry: ToolchainRegistry = DEFAULT_REGISTRY) -> ToolchainSelection:
    """Return the components to install for *source* on a machine holding *present*.

    Args:
        present: Toolchain name to whether the machine already has it.
        requested: Toolchains to install whatever the machine has.
        gpu: Whether the run may provision the detected GPU's toolkit.
        chosen: The toolchain the module's settings select.

    Raises UnknownToolchainError when *requested* holds a name the table does not carry.
    """
    for name in requested:
        registry.row(name)
    wanted = {_member_to_install(members, present, chosen)
              for members in required_groups(source, registry).values()}
    return ToolchainSelection(frozenset({name for name in wanted if name} | set(requested)),
                              gpu and any(dep.gpu_only for dep in source.all()))
