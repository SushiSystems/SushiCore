# test_toolkit_offer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what each shipped backend offers to install."""

import pytest

from sushicore.provision.gpu.registry import DEFAULT_REGISTRY

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("maker", "platforms"), [
    ("nvidia", {"linux", "windows"}), ("amd", {"linux", "windows"}), ("intel", {"linux"}),
])
def test_a_maker_needs_a_toolkit_where_its_driver_is_not_enough(maker, platforms):
    """An Intel GPU on Windows runs the SPIR-V image with the driver it already has."""
    assert set(DEFAULT_REGISTRY.for_probe_vendor(maker).toolkit.platforms) == platforms
