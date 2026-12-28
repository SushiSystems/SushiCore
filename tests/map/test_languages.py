# test_languages.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the languages of the map share no file."""

from __future__ import annotations

import pytest

from sushicore.map.languages import K_LANGUAGES


pytestmark = pytest.mark.small


@pytest.mark.parametrize(("path", "readers"), [("x.cpp", 1), ("x.py", 1), ("x.comp", 1), ("x.md", 0)])
def test_a_file_is_read_by_one_language_at_most(path, readers):
    """Finds one reader for a source file and none for a page."""
    languages = [make((), {}) for make in K_LANGUAGES]
    assert sum(language.reads(path) for language in languages) == readers
