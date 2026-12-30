# toolchain_toolkits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds what kernels are compiled with on this machine, for the toolchain a module chose."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import final

from ..devices import DeviceToolkits, MakerToolkit
from .config import ProvisionConfig
from .registered_toolkits import RegisteredToolkits
from .toolchains.registry import DEFAULT_REGISTRY, ToolchainRegistry


@final
class ToolchainToolkits:
    """The tools the chosen toolchain brings, and the toolkit of the maker for every other GPU.

    Args:
        settings: Returns the settings that name the toolchain; called at each question, never before.
        registered: Returns what knows the toolkits of the makers, for those settings.
        registry: The toolchains there are.
    """

    def __init__(self, settings: Callable[[], ProvisionConfig],
                 registered: Callable[[ProvisionConfig], DeviceToolkits] = RegisteredToolkits,
                 registry: ToolchainRegistry = DEFAULT_REGISTRY) -> None:
        """Store what is asked."""
        self._settings = settings
        self._registered = registered
        self._registry = registry

    def toolkit_of(self, maker: str, architectures: Sequence[str]) -> MakerToolkit | None:
        """Return what kernels for the GPUs of *maker* need, or None when the driver is enough.

        Raises:
            UnknownToolchainError: The settings name a toolchain the table does not carry.
        """
        settings = self._settings()
        own = self._registry.row(settings.toolchain).installer.own_tools.get(maker)
        if own is not None:
            return own.locate(settings)
        return self._registered(settings).toolkit_of(maker, architectures)
