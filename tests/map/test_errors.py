# test_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that every failure of the dependency map shares one base."""

from __future__ import annotations

import pytest

from sushicore.map.errors import AmbiguousModuleError, MapError, UnknownModuleError


pytestmark = pytest.mark.small


@pytest.mark.parametrize("error", [UnknownModuleError, AmbiguousModuleError])
def test_every_map_error_is_caught_as_a_map_error(error):
    """Catches each specific error through the base class."""
    assert issubclass(error, MapError)
