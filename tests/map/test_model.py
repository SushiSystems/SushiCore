# test_model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how a location in a repository is written."""

from __future__ import annotations

import pytest

from sushicore.map.model import Location


pytestmark = pytest.mark.small


def test_location_is_written_as_path_and_line():
    """Writes a location the way an editor can open it."""
    assert str(Location("modules/core/id.hpp", 12)) == "modules/core/id.hpp:12"
