# unmeasured_adapter.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the display adapters no benchmark could reach."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from typing import final

from ..finding import Finding, Severity
from ..fleet import Fleet


@final
class UnmeasuredAdapterRule:
    """Reports an adapter whose maker has more adapters in the machine than the programs saw devices.

    A device states its maker as the fact `vendor_id`; an adapter with no maker is a virtual one.
    """

    def find(self, fleet: Fleet) -> Iterable[Finding]:
        """Yields one finding for each adapter left over."""
        for report in fleet.reports:
            known = (*(measured.device for measured in report.devices), *report.unselected)
            seen = Counter(f"{device.facts['vendor_id']:04x}" for device in known
                           if isinstance(device.facts.get("vendor_id"), int)
                           and device.facts.get("is_cpu") is not True)
            for adapter in report.machine.adapters:
                if not adapter.vendor_id:
                    continue
                if seen[adapter.vendor_id] > 0:
                    seen[adapter.vendor_id] -= 1
                    continue
                yield Finding(Severity.BROKEN, "unmeasured adapter", adapter.name, "whole device",
                              f"the machine has it (driver {adapter.driver or 'unknown'}), and the "
                              "benchmarks saw no device for it: the driver lists none, or the "
                              "programs hold no kernels for its architecture")
