# cuda_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Chooses the CUDA release a machine gets: the newest one its driver runs whose compiler
builds for every card in it.

NVIDIA removes architectures from the compiler only in a major release, so the newest release
of each major speaks for the whole major. Walking majors newest first therefore asks at most
one compiler per major, and a Pascal card stops the walk at 12.x on its own.
"""

from __future__ import annotations

import itertools
import typing

from .cuda_hardware import NvidiaHardware
from .cuda_release import Version

#: Returns the architectures the compiler of a release builds for, such as ``{"75", "89"}``.
ArchitectureProbe = typing.Callable[[Version], frozenset[str]]


def is_fitting(hardware: NvidiaHardware, version: Version, built: frozenset[str]) -> bool:
    """Report whether the driver runs *version* and its compiler builds for every card.

    Args:
        built: The architectures the compiler of *version* builds for.
    """
    return _runs_on(hardware, version) and frozenset(hardware.architectures) <= built


def select_release(hardware: NvidiaHardware, versions: typing.Iterable[Version],
                   supported_architectures: ArchitectureProbe) -> Version | None:
    """Return the release to install, or None when no published release fits.

    Args:
        hardware: The cards and the driver's CUDA ceiling.
        versions: The published releases, in any order.
        supported_architectures: Asks one release's compiler which architectures it builds.
    """
    runnable = sorted((v for v in versions if _runs_on(hardware, v)), reverse=True)
    for _major, releases in itertools.groupby(runnable, key=lambda v: v[0]):
        newest = next(releases)
        if is_fitting(hardware, newest, supported_architectures(newest)):
            return newest
    return None


def _runs_on(hardware: NvidiaHardware, version: Version) -> bool:
    """Report whether the driver runs programs of *version*; any will do without a driver."""
    return hardware.driver_cuda is None or version[:2] <= hardware.driver_cuda
