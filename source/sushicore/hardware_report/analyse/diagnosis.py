# diagnosis.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs every rule over a fleet and orders what they find."""

from __future__ import annotations

from collections.abc import Sequence

from .finding import Finding, FindingRule
from .fleet import Fleet
from .rules.above_ceiling import AboveCeilingRule
from .rules.battery_power import BatteryPowerRule
from .rules.behind_peers import BehindPeersRule
from .rules.below_ceiling import BelowCeilingRule
from .rules.dead_program import DeadProgramRule
from .rules.drift import DriftRule
from .rules.fault_at_exit import FaultAtExitRule
from .rules.host_overhead import HostOverheadRule
from .rules.lost_measurement import LostMeasurementRule
from .rules.many_launches import ManyLaunchesRule
from .rules.size_cliff import SizeCliffRule
from .rules.slow_device import SlowDeviceRule
from .rules.unmeasured_adapter import UnmeasuredAdapterRule
from .rules.unstable_timing import UnstableTimingRule

#: Every rule; a new kind of trouble is a new file under `rules/` and a line here.
K_RULES: tuple[FindingRule, ...] = (
    DeadProgramRule(), UnmeasuredAdapterRule(), BehindPeersRule(), BelowCeilingRule(),
    SizeCliffRule(), ManyLaunchesRule(), HostOverheadRule(), UnstableTimingRule(), DriftRule(),
    AboveCeilingRule(), BatteryPowerRule(), LostMeasurementRule(), FaultAtExitRule(),
    SlowDeviceRule(),
)


def diagnose(fleet: Fleet, rules: Sequence[FindingRule] = K_RULES) -> list[Finding]:
    """Returns what *rules* find in *fleet*, the broken first and then the heaviest."""
    found = [finding for rule in rules for finding in rule.find(fleet)]
    return sorted(found, key=lambda finding: (finding.severity, -finding.weight))
