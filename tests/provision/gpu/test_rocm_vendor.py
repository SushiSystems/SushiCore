# test_rocm_vendor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""AMD's answers: the family that covers the cards, the override, and the install."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.gpu.amd_hardware import AmdHardware
from sushicore.provision.gpu.rocm_package import RocmPackage
from sushicore.provision.gpu.rocm_tarball_index import RocmIndexError
from sushicore.provision.gpu.rocm_vendor import RocmVendor
from sushicore.provision.gpu.rocm_vendor_memory import (
    InMemoryTarballIndex,
    InMemoryTarballInstaller,
)

pytestmark = pytest.mark.small


def _p(version: tuple[int, ...], family: str) -> RocmPackage:
    """Return a tarball of *family* at *version*."""
    return RocmPackage(version, family, f"https://example.invalid/{family}")


K_PACKAGES = [_p((7, 13, 0), "gfx110X-all"), _p((7, 13, 0), "gfx103X-all"),
              _p((7, 12, 0), "gfx110X-all")]

K_CARD = AmdHardware(("gfx1103",))


@pytest.fixture
def parts():
    """Return a ROCm vendor for one RDNA3 card, and the installer it installs through."""
    installer = InMemoryTarballInstaller()
    vendor = RocmVendor(lambda: K_CARD, InMemoryTarballIndex(K_PACKAGES),
                        installer)
    return vendor, installer


def test_an_override_release_keeps_the_family_the_cards_need(parts):
    """Check that ``7.12`` picks 7.12.0 of the RDNA3 family."""
    vendor, _installer = parts

    assert vendor.resolve_override("7.12", K_CARD) == "7.12.0-gfx110X-all"


def test_an_override_with_a_family_names_it_exactly(parts):
    """Check that a full label is taken as written."""
    vendor, _installer = parts

    assert vendor.resolve_override("7.13.0-gfx103X-all", K_CARD) == "7.13.0-gfx103X-all"


def test_an_override_that_is_not_a_release_raises(parts):
    """Check that a word is refused with the vendor's own error."""
    vendor, _installer = parts

    with pytest.raises(RocmIndexError):
        vendor.resolve_override("latest", K_CARD)


def test_install_hands_the_listed_tarball_to_the_installer(parts, recording_console):
    """Check that a label becomes the right tarball."""
    vendor, installer = parts

    vendor.install("7.12.0-gfx110X-all", recording_console)

    assert installer.installed == [_p((7, 12, 0), "gfx110X-all")]


def test_a_label_no_longer_listed_raises(parts, recording_console):
    """Check that a release AMD withdrew is reported."""
    vendor, _installer = parts

    with pytest.raises(RocmIndexError):
        vendor.install("6.0.0-gfx110X-all", recording_console)


@pytest.mark.parametrize(("targets", "label", "warnings"), [
    (("gfx1100", "gfx1103"), "7.13.0-gfx110X-all", []),
    (("gfx1100", "gfx1036"), "7.13.0-gfx110X-all",
     ["AMD publishes no ROCm for these cards together; 7.13.0-gfx110X-all is the one of gfx1100, "
      "without libraries for gfx1036."]),
    (("gfx906",), None, []),
], ids=["one family", "two families", "no family"])
def test_a_card_the_chosen_tarball_leaves_out_is_named(targets, label, warnings, recording_console):
    """Check that a machine with cards of two families gets one tarball and is told what it lacks."""
    vendor = RocmVendor(lambda: None, InMemoryTarballIndex(K_PACKAGES), InMemoryTarballInstaller(),
                        platform="windows")

    assert vendor.choose(AmdHardware(targets), recording_console) == label
    assert recording_console.texts("warn") == warnings


def test_the_vendor_serves_the_architectures_it_is_given(parts):
    """Check that the cards of the driver are not taken in place of the chosen ones."""
    vendor, _installer = parts

    assert vendor.hardware_for(["gfx1036"]) == AmdHardware(("gfx1036",))


@pytest.mark.parametrize(("targets", "serves"), [
    (("gfx1103",), True), (("gfx1103", "gfx1200"), False),
])
def test_a_toolkit_on_the_disk_serves_the_cards_it_has_libraries_of(targets, serves):
    """Check a toolkit that builds for gfx1036 and gfx1103."""
    vendor = RocmVendor(lambda: K_CARD, InMemoryTarballIndex(K_PACKAGES),
                        InMemoryTarballInstaller(),
                        built=lambda root: frozenset({"gfx1036", "gfx1103"}))

    assert vendor.serves(Path("rocm"), AmdHardware(targets)) is serves
