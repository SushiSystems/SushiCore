# device_setting.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the words a person sets a device to."""

from __future__ import annotations

from .device_level import DeviceLevel

#: Makes the device the main one.
K_MAIN = "main"

#: Forgets the choice, so that the automatic rule decides.
K_AUTO = "auto"

K_SETTINGS = (*(level.value for level in DeviceLevel), K_MAIN, K_AUTO)
