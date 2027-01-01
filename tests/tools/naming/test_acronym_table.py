# test_acronym_table.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the acronym table."""

from __future__ import annotations

import unittest

import pytest

from sushicore.tools.naming.acronym_table import K_AMBIGUOUS, spellings


pytestmark = pytest.mark.small


class AcronymTableTest(unittest.TestCase):
    def test_no_ambiguous_word_is_enforced(self) -> None:
        self.assertEqual(set(), set(spellings()) & {word.lower() for word in K_AMBIGUOUS.split()})

    def test_a_repository_adds_its_own(self) -> None:
        self.assertEqual("ZQX", spellings(("ZQX",))["zqx"])
