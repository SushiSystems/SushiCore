# test_json_fields.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a member of the wrong shape is refused with its place."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.errors import ReportFormatError
from sushicore.hardware_report.record.json_fields import JsonFields

pytestmark = pytest.mark.small


def test_a_member_is_read_by_its_type():
    """Returns each member as Python holds it."""
    fields = JsonFields({"a": "x", "b": 2, "c": [1, 2.5]}, "top", ("a", "b", "c"))
    assert (fields.text("a"), fields.whole("b"), fields.numbers("c")) == ("x", 2, (1.0, 2.5))


@pytest.mark.parametrize(("value", "read", "message"), [
    ({"a": 1}, "text", "top.a is not a text"),
    ({"a": True}, "whole", "top.a is not a whole number"),
    ({"a": float("nan")}, "number", "top.a is not a finite number"),
    ({"a": [1, "x"]}, "numbers", r"top.a\[1\] is not a finite number"),
    ({"a": 3}, "texts", "top.a is not a list"),
    ({}, "text", "top has no 'a'"),
])
def test_a_wrong_member_is_named(value, read, message):
    """Raises with the path of the member and what it should be."""
    with pytest.raises(ReportFormatError, match=message):
        getattr(JsonFields(value, "top", ("a",)), read)("a")


def test_an_unknown_key_is_refused():
    """Raises where a file of another shape would otherwise lose a member silently."""
    with pytest.raises(ReportFormatError, match="unknown key 'z'"):
        JsonFields({"z": 1}, "top", ("a",))


def test_a_child_carries_the_path():
    """Names the whole way down to the member that is wrong."""
    children = JsonFields({"a": [{"b": 1}]}, "top", ("a",)).children("a", ("b",))
    with pytest.raises(ReportFormatError, match=r"top.a\[0\].b is not a text"):
        children[0].text("b")
