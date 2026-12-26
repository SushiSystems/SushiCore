# amd_hardware.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What the amdgpu kernel driver reports about this machine: the ISA of each AMD card.

The driver publishes one node per agent under ``/sys/class/kfd/kfd/topology/nodes``. Its
``gfx_target_version`` packs the ISA as ``major * 10000 + minor * 100 + stepping``, and the ISA
name spells minor and stepping in hexadecimal: 90010 is ``gfx90a``, 110003 is ``gfx1103``. A
CPU node reports 0, and ``simd_count`` tells a strong card from a weak one.
"""

from __future__ import annotations

import dataclasses
import logging
import re
import typing
from pathlib import Path

_log = logging.getLogger(__name__)

#: Where the amdgpu driver lists its agents.
K_KFD_NODES = Path("/sys/class/kfd/kfd/topology/nodes")

K_SIMD_COUNT = re.compile(r"^simd_count\s+(\d+)\s*$", re.MULTILINE)

K_TARGET_VERSION = re.compile(r"^gfx_target_version\s+(\d+)\s*$", re.MULTILINE)


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class AmdHardware:
    """The AMD cards of a machine.

    Args:
        targets: Each distinct ISA, the strongest card's first: ``("gfx1100", "gfx1036")``.
    """

    targets: tuple[str, ...]

    def architectures_named(self) -> tuple[str, ...]:
        """Return each ISA, sorted, so that the order of the cards changes nothing."""
        return tuple(sorted(self.targets))

    def describe(self) -> str:
        """Return the cards for a console line."""
        return ", ".join(self.targets)

    def fingerprint(self) -> str:
        """Return a stable text that changes when a card does."""
        return f"gfx={','.join(self.architectures_named())}"


def strongest_first(cards: typing.Iterable[tuple[str, int]]) -> AmdHardware | None:
    """Build the record from the ISA and the number of units of each card, or None without one."""
    units: dict[str, int] = {}
    for target, count in cards:
        units[target] = max(count, units.get(target, 0))
    return AmdHardware(tuple(sorted(units, key=lambda t: (-units[t], t)))) if units else None


def served_hardware(architectures: typing.Iterable[str],
                    driver: AmdHardware | None) -> AmdHardware | None:
    """Return what a toolkit is chosen for, or None when nothing names an architecture.

    Args:
        architectures: The ISAs kernels are compiled for; empty means every card.
        driver: The cards the driver reports, whose order is kept; None without a driver.
    """
    wanted = set(architectures)
    if not wanted:
        return driver
    here = tuple(target for target in (driver.targets if driver else ()) if target in wanted)
    return AmdHardware((*here, *sorted(wanted.difference(here))))


def target_name(version: int) -> str:
    """Return the ISA name a ``gfx_target_version`` stands for, such as ``gfx90a``."""
    major, rest = divmod(version, 10000)
    minor, stepping = divmod(rest, 100)
    return f"gfx{major}{minor:x}{stepping:x}"


def parse_targets(properties: typing.Iterable[str]) -> AmdHardware | None:
    """Build the record from the text of each node's ``properties``, or None without a card."""
    return strongest_first((target_name(version), _number(K_SIMD_COUNT, text)) for text in properties
                           if (version := _number(K_TARGET_VERSION, text)))


def _number(line: re.Pattern[str], text: str) -> int:
    """Return the number *line* finds in *text*, or 0."""
    match = line.search(text)
    return int(match.group(1)) if match else 0


def query_hardware(nodes: Path = K_KFD_NODES) -> AmdHardware | None:
    """Read the driver's topology; None when there is no amdgpu driver or no AMD card."""
    try:
        texts = [path.read_text(encoding="utf-8") for path in nodes.glob("*/properties")]
    except OSError as error:
        _log.info("%s could not be read (%s: %s)", nodes, type(error).__name__, error)
        return None
    return parse_targets(texts)
