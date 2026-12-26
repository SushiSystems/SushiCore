# backend_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A toolkit locator that answers a fixed install and records its calls, touching no machine."""

from __future__ import annotations

import typing
from typing import Any

from .backend import ToolkitInstall

if typing.TYPE_CHECKING:
    from ..config import ProvisionConfig


@typing.final
class InMemoryToolkitLocator:
    """Locates a fixed toolkit, provisions with a fixed outcome and records every call.

    Args:
        install: What ``locate`` returns; ``None`` stands for a toolkit that is not installed.
        is_fitting: Whether ``locate_for`` returns it too.
        provisioned: What ``provision`` returns.
        fail_with: Raised by ``locate`` after it records the call; ``None`` raises nothing.
    """

    def __init__(self, install: ToolkitInstall | None = None, *, is_fitting: bool = True,
                 provisioned: bool = True, fail_with: Exception | None = None) -> None:
        """Start with no recorded calls."""
        self._install = install
        self._is_fitting = is_fitting
        self._provisioned = provisioned
        self._fail_with = fail_with
        self.located: list["ProvisionConfig"] = []
        self.provisioned_with: list[tuple["ProvisionConfig", bool]] = []
        self.architectures: list[tuple[str, ...]] = []

    def locate(self, cfg: "ProvisionConfig") -> ToolkitInstall | None:
        """Record *cfg*, then raise the configured error or return the fixed install."""
        self.located.append(cfg)
        if self._fail_with is not None:
            raise self._fail_with
        return self._install

    def locate_for(self, cfg: "ProvisionConfig",
                   architectures: typing.Sequence[str]) -> ToolkitInstall | None:
        """Return the fixed install when it was said to fit."""
        return self.locate(cfg) if self._is_fitting else None

    def provision(self, cfg: "ProvisionConfig", dry_run: bool, console: Any,
                  architectures: typing.Sequence[str] = ()) -> bool:
        """Record the arguments, change nothing and return the fixed outcome."""
        self.provisioned_with.append((cfg, dry_run))
        self.architectures.append(tuple(architectures))
        return self._provisioned
