# errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines what the choice of devices raises."""

from __future__ import annotations

from ..errors import SushiCoreError


class DevicesError(SushiCoreError):
    """Reports a failure of the choice of devices; the message is for the person at the terminal."""


class ChoiceFormatError(DevicesError):
    """Reports a choice whose text is not in the form its reader was written for."""


class UnknownVersionError(ChoiceFormatError):
    """Reports a choice written by a newer program."""


class UnknownDeviceError(DevicesError):
    """Reports a name that fits no device of the machine."""


class AmbiguousDeviceError(DevicesError):
    """Reports a name that fits several devices where one is asked for."""


class TargetFormatError(DevicesError):
    """Reports a text that names no GPU architectures of a build."""
