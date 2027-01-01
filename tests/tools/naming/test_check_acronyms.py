# test_check_acronyms.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the acronym checker."""

from __future__ import annotations

import unittest

import pytest
from pathlib import Path

from sushicore.tools.checking.source_file import SourceFile
from sushicore.tools.naming.check_acronyms import NamedSource, is_own_source, rule_acronym_spelling


pytestmark = pytest.mark.small


class CheckAcronymsTest(unittest.TestCase):
    def test_a_finding_names_the_right_spelling(self) -> None:
        source = SourceFile(Path("a.hpp"), "\nstruct BodyId {};\n")
        issues = list(rule_acronym_spelling(NamedSource(source, frozenset())))
        self.assertEqual([(2, "`BodyId` writes `Id`; the acronym is `ID`")],
                         [(issue.line, issue.message) for issue in issues])

    def test_an_allowed_name_passes(self) -> None:
        source = SourceFile(Path("a.hpp"), "struct BodyId {};\n")
        self.assertEqual([], list(rule_acronym_spelling(NamedSource(source, frozenset({"BodyId"})))))

    def test_foreign_folders_are_left_out(self) -> None:
        self.assertFalse(is_own_source(Path("r/third_party/a.hpp"), Path("r")))
        self.assertTrue(is_own_source(Path("r/source/a.hpp"), Path("r")))
