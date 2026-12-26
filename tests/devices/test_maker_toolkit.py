# test_maker_toolkit.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what a toolkit says of itself when little is known."""

import pytest

from sushicore.devices import MakerToolkit

pytestmark = pytest.mark.small


def test_a_toolkit_with_a_name_alone_is_not_installed():
    """A caller that knows only the name claims neither a folder nor a price."""
    toolkit = MakerToolkit("ROCm")
    assert (toolkit.folder, toolkit.cost, toolkit.is_ours) == (None, "", False)
