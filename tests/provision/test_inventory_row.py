# test_inventory_row.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the statuses a row of the inventory can carry."""

import pytest

from sushicore.provision.inventory_row import K_MISSING, K_NOT_NEEDED, K_OK

pytestmark = pytest.mark.small


def test_the_statuses_are_the_words_other_programs_read():
    """SushiHub's application compares these words in the events of ``hub doctor --json``."""
    assert (K_OK, K_MISSING, K_NOT_NEEDED) == ("OK", "MISSING", "NOT NEEDED")
