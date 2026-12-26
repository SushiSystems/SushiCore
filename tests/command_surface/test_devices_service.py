# test_devices_service.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a devices request lists by default and cannot be changed."""

from __future__ import annotations

import dataclasses

import pytest

from sushicore.command_surface.devices_service import DevicesRequest

pytestmark = pytest.mark.small


def test_a_request_by_default_asks_for_the_list():
    """Names no device, no level and no picker."""
    request = DevicesRequest()
    assert (request.name, request.setting, request.choose) == (None, None, False)


def test_a_request_cannot_be_changed_by_the_service():
    """Refuses a new name."""
    with pytest.raises(dataclasses.FrozenInstanceError):
        DevicesRequest().name = "3080"
