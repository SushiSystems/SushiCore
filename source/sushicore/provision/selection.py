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


def components(registry: ToolchainRegistry = DEFAULT_REGISTRY) -> tuple[Component, ...]:
    """Return every component a run can install, in the order of the table of toolchains.

    The GPU toolkits are not among them, since they follow the levels of the devices.
    """
    return tuple(Component(row.name, row.building.description) for row in registry.rows())


def selection_of(keys: Collection[str], *, gpu: bool = True) -> ToolchainSelection:
    """Return the selection that installs the components *keys*.

    Args:
        gpu: Whether the run serves GPUs, those whose level says so.
    """
    return ToolchainSelection(frozenset(keys), gpu)


def enabled_keys(chosen: ToolchainSelection,
                 registry: ToolchainRegistry = DEFAULT_REGISTRY) -> list[str]:
    """Return the key of every component *chosen* turns on, in table order."""
    return [name for name in registry.names() if chosen.includes(name)]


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


def _member_to_install(members: Sequence[str], present: Mapping[str, bool], chosen: str,
                       registry: ToolchainRegistry) -> str | None:
    """Return the toolchain of a group a run installs, or None when the machine has enough.

    A build uses *chosen*, so another member of the group does not stand in for it, and one that
    renews itself is installed again. A group without the choice is satisfied by any member.
    """
    if chosen in members:
        is_kept = present.get(chosen) and not registry.row(chosen).installer.renews
        return None if is_kept else chosen
    return None if any(present.get(member) for member in members) else members[0]


def _gpu_needs(names: Collection[str], registry: ToolchainRegistry) -> tuple[frozenset[str], bool]:
    """Return the makers whose toolkit no toolchain of *names* needs, and whether one needs adapters.

    Without a toolchain every toolkit and adapter is needed.
    """
    installers = [registry.row(name).installer for name in names]
    if not installers:
        return frozenset(), True
    return (frozenset.intersection(*(frozenset(each.own_tools) for each in installers)),
            any(each.loads_adapters for each in installers))


def derive(source: IDependencySource, present: Mapping[str, bool], *,
           requested: Sequence[str] = (), chosen: str = "",
           registry: ToolchainRegistry = DEFAULT_REGISTRY) -> ToolchainSelection:
    """Return the components to install for *source* on a machine holding *present*.

    Args:
        present: Toolchain name to whether the machine already has it.
        requested: Toolchains to install whatever the machine has.
        chosen: The toolchain the module's settings select.

    Raises UnknownToolchainError when *requested* holds a name the table does not carry.
    """
    for name in requested:
        registry.row(name)
    required = required_groups(source, registry).values()
    wanted = {_member_to_install(members, present, chosen, registry) for members in required}
    toolchains = frozenset({name for name in wanted if name} | set(requested))
    in_use = {chosen} if any(chosen in members for members in required) else set()
    own_tools, adapters = _gpu_needs(toolchains | in_use, registry)
    return ToolchainSelection(toolchains, any(dep.gpu_only for dep in source.all()),
                              own_tools, adapters)
