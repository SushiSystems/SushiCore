# test_target_architecture.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which words are architectures."""

from __future__ import annotations

import pytest

from sushicore.devices import TargetArchitecture, target_named

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("word", "target"), [
    ("gfx1200", TargetArchitecture("amd", "gfx1200")), (" GFX90A ", TargetArchitecture("amd", "gfx90a")),
    ("sm_86", TargetArchitecture("nvidia", "sm_86")), ("3080", None), ("sm86", None), ("gfx", None),
])
def test_an_architecture_is_known_by_its_form(word, target):
    """Reads the forms of both makers and refuses what is near them."""
    assert target_named(word) == target
