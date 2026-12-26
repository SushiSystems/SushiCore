# registry.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The ordered set of declared GPU backends and lookups over it."""

from __future__ import annotations

from collections.abc import Collection
from typing import final

from ...devices import TargetArchitecture
from ...errors import SushiCoreError
from .backend import GpuBackendSpec
from .cuda import CUDA
from .level_zero import LEVEL_ZERO
from .rocm import ROCM


class DuplicateBackendError(SushiCoreError, ValueError):
    """Reports two GPU backend specs that share a vendor or a probe key."""


@final
class Registry:
    """An ordered, duplicate-free set of :class:`GpuBackendSpec`.

    Args:
        specs: The backends to register, in report order.

    Raises:
        DuplicateBackendError: When two specs share a vendor name or a probe key.
    """

    def __init__(self, specs: tuple[GpuBackendSpec, ...]) -> None:
        """Validate and store *specs*, indexing them by vendor and probe key."""
        by_vendor: dict[str, GpuBackendSpec] = {}
        by_probe: dict[str, GpuBackendSpec] = {}
        for spec in specs:
            if spec.vendor in by_vendor:
                raise DuplicateBackendError(f"Duplicate GPU backend vendor: '{spec.vendor}'")
            if spec.probe_vendor in by_probe:
                raise DuplicateBackendError(f"Duplicate GPU backend probe vendor: '{spec.probe_vendor}'")
            by_vendor[spec.vendor] = spec
            by_probe[spec.probe_vendor] = spec
        self._specs = tuple(specs)
        self._by_vendor = by_vendor
        self._by_probe = by_probe

    def all(self) -> tuple[GpuBackendSpec, ...]:
        """Return every registered backend, in report order."""
        return self._specs

    def for_makers(self, makers: Collection[str]) -> Registry:
        """Return the backends that serve the GPUs of *makers*, in report order."""
        return Registry(tuple(spec for spec in self._specs if spec.probe_vendor in makers))

    def any_machine_targets(self, platform: str) -> tuple[TargetArchitecture, ...]:
        """Return an architecture of each maker whose kernels need a toolkit on *platform*.

        A toolkit that serves them compiles for every GPU a build for any machine reaches.
        """
        return tuple(TargetArchitecture(spec.probe_vendor, spec.any_machine)
                     for spec in self._specs if spec.any_machine
                     and spec.toolkit is not None and platform in spec.toolkit.platforms)

    def for_probe_vendor(self, key: str) -> GpuBackendSpec | None:
        """Return the backend whose probe key is *key*, or None."""
        return self._by_probe.get(key)

    def for_vendor(self, name: str) -> GpuBackendSpec | None:
        """Return the backend whose own vendor name is *name*, or None."""
        return self._by_vendor.get(name)


BACKENDS: tuple[GpuBackendSpec, ...] = (CUDA, ROCM, LEVEL_ZERO)

DEFAULT_REGISTRY = Registry(BACKENDS)
