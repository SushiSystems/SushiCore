# test_device_setting.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The words a person sets a device to."""

from __future__ import annotations

import pytest

from sushicore.devices.device_setting import K_SETTINGS

pytestmark = pytest.mark.small


def test_the_words_go_from_off_to_the_automatic_rule():
    """Check the order the help shows them in: the levels, then the two that are no level."""
    assert K_SETTINGS == ("off", "build", "use", "share", "main", "auto")
