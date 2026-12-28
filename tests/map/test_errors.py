# test_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that every failure of the dependency map shares one base."""

from __future__ import annotations

import pytest

from sushicore.errors import SushiCoreError
from sushicore.map.errors import (
    AcceptedFindingsError,
    AmbiguousModuleError,
    MapError,
    UnknownModuleError,
    UnknownRuleError,
)


pytestmark = pytest.mark.small


@pytest.mark.parametrize("error", [
    UnknownModuleError, AmbiguousModuleError, UnknownRuleError, AcceptedFindingsError,
])
def test_every_map_error_is_caught_as_a_map_error(error):
    """Catches each specific error through the base class."""
    assert issubclass(error, MapError)


def test_a_map_error_is_printed_by_the_entry_point_as_one_line():
    """Keeps the base inside the one type `sushicore.entry.run` catches."""
    assert issubclass(MapError, SushiCoreError)
