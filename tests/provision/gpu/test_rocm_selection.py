# test_rocm_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The newest release with one family covering every card is chosen, the leanest family first."""

from __future__ import annotations

import pytest

from sushicore.provision.gpu.amd_hardware import AmdHardware
from sushicore.provision.gpu.rocm_package import RocmPackage
from sushicore.provision.gpu.rocm_selection import select_package


pytestmark = pytest.mark.small


def _p(version: tuple[int, ...], family: str) -> RocmPackage:
    """Return a tarball of *family* at *version*."""
    return RocmPackage(version, family, f"https://example.invalid/{family}")


K_PACKAGES = [
    _p((7, 13, 0), "gfx103X-all"), _p((7, 13, 0), "gfx110X-all"),
    _p((7, 10, 0), "gfx110X-dgpu"), _p((7, 13, 0), "gfx1151"), _p((7, 12, 0), "gfx1151"),
    _p((7, 13, 0), "gfx115X-all"),
]


def test_the_newest_release_of_the_covering_family_is_chosen():
    """Check that an RDNA3 iGPU gets 7.13.0 gfx110X-all."""
    chosen = select_package(AmdHardware(("gfx1103",)), K_PACKAGES)

    assert chosen.label == "7.13.0-gfx110X-all"


def test_an_exact_family_beats_a_wildcard_one():
    """Check that gfx1151 is preferred to gfx115X-all for the same release."""
    assert select_package(AmdHardware(("gfx1151",)), K_PACKAGES).family == "gfx1151"


def test_cards_no_single_family_covers_get_the_one_of_the_strongest():
    """Check that an RDNA3 card beside an RDNA2 processor graphics gets the RDNA3 tarball."""
    chosen = select_package(AmdHardware(("gfx1100", "gfx1036")), K_PACKAGES)

    assert chosen.label == "7.13.0-gfx110X-all"


def test_cards_no_family_covers_get_nothing():
    """Check that an ISA AMD publishes no family for finds no tarball."""
    assert select_package(AmdHardware(("gfx906",)), K_PACKAGES) is None


def test_two_cards_of_one_family_share_its_tarball():
    """Check that two RDNA3 cards get the family that covers both."""
    chosen = select_package(AmdHardware(("gfx1100", "gfx1103")), K_PACKAGES)

    assert chosen.label == "7.13.0-gfx110X-all"
