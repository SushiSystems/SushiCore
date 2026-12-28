# errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what the dependency map raises."""

from __future__ import annotations

from sushicore.errors import SushiCoreError


class MapError(SushiCoreError):
    """Reports a failure of the dependency map; the message is for the person at the terminal."""


class UnknownModuleError(MapError):
    """Reports a name that no module of the repository answers to."""


class AmbiguousModuleError(MapError):
    """Reports a name that more than one module answers to."""


class UnknownRuleError(MapError):
    """Reports a name that no rule answers to."""


class AcceptedFindingsError(MapError):
    """Reports a list of accepted findings that cannot be read as one."""
