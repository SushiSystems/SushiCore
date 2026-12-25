# linux.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The probe plan of the Linux target."""

from __future__ import annotations

from typing import final

from ..config import ProvisionConfig
from ..dependency_home import DEFAULT_HOME, DependencyHome
from ..probe_plan import PROBE_PLANS, IProbePlan
from ..target import K_LINUX


@final
class LinuxProbePlan(IProbePlan):
    """Records no tool path: the package manager puts the build tools on PATH."""

    def __init__(self, *, home: DependencyHome = DEFAULT_HOME) -> None:
        """Accept the home every plan is built with; nothing below it is read here."""

    def resolve_local_config(self, cfg: ProvisionConfig) -> dict[str, str]:
        """Return no path."""
        return {}


PROBE_PLANS.register_factory(K_LINUX, LinuxProbePlan)
