# test_device_kind.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which kinds are GPUs."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceKind

pytestmark = pytest.mark.small


def test_only_the_processor_is_no_gpu():
    """Counts a GPU inside a processor as a GPU."""
    assert [kind.value for kind in DeviceKind if kind.is_gpu] == ["card", "integrated"]
