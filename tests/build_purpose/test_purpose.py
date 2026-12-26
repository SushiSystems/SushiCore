# test_purpose.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A purpose is spelled as a person types it and as a tree's folder says it."""

from __future__ import annotations

import pytest

from sushicore.build_purpose import Purpose


@pytest.mark.small
def test_the_two_purposes_are_the_words_a_person_types():
    assert [purpose.value for purpose in Purpose] == ["this-machine", "any-machine"]
