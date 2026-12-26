# test_amd_hardware.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The amdgpu topology becomes the ISA name of each card."""

from __future__ import annotations

import pytest

from sushicore.provision.gpu.amd_hardware import (
    AmdHardware, parse_targets, query_hardware, served_hardware, target_name,
)



@pytest.mark.small
@pytest.mark.parametrize(("version", "name"), [
    (90010, "gfx90a"), (110003, "gfx1103"), (100300, "gfx1030"), (120001, "gfx1201"),
    (90008, "gfx908"),
])
def test_target_name_spells_minor_and_stepping_in_hex(version, name):
    """Check the packed version against the ISA names AMD uses."""
    assert target_name(version) == name


@pytest.mark.small
def test_parse_targets_skips_the_cpu_and_collapses_twins():
    """Check that the CPU's 0 is dropped, equal cards count once and the strongest is first."""
    nodes = ["cpu_cores_count 12\ngfx_target_version 0\n",
             "simd_count 4\ngfx_target_version 100306\n",
             "simd_count 192\ngfx_target_version 110000\n",
             "simd_count 192\ngfx_target_version 110000\n"]

    assert parse_targets(nodes) == AmdHardware(("gfx1100", "gfx1036"))


@pytest.mark.small
def test_parse_targets_without_a_card_is_none():
    """Check that a CPU-only topology yields no record."""
    assert parse_targets(["gfx_target_version 0\n"]) is None


@pytest.mark.medium
def test_query_hardware_reads_the_node_files(tmp_path):
    """Check that each node folder's properties file is read."""
    for index, version in enumerate((0, 110003)):
        node = tmp_path / str(index)
        node.mkdir()
        (node / "properties").write_text(f"gfx_target_version {version}\n", encoding="utf-8")

    assert query_hardware(tmp_path) == AmdHardware(("gfx1103",))


@pytest.mark.medium
def test_query_hardware_without_the_driver_is_none(tmp_path):
    """Check that a missing topology folder means no AMD card."""
    assert query_hardware(tmp_path / "absent") is None


@pytest.mark.small
def test_fingerprint_changes_with_the_cards():
    """Check that adding a card changes the fingerprint."""
    assert (AmdHardware(("gfx1103",)).fingerprint()
            != AmdHardware(("gfx1030", "gfx1103")).fingerprint())


@pytest.mark.small
@pytest.mark.parametrize(("architectures", "driver", "expected"), [
    (("gfx1200",), AmdHardware(("gfx1200", "gfx1036")), ("gfx1200",)),
    (("gfx1036", "gfx900", "gfx1200"), AmdHardware(("gfx1200", "gfx1036")),
     ("gfx1200", "gfx1036", "gfx900")),
    (("gfx1200",), None, ("gfx1200",)),
    ((), AmdHardware(("gfx1200", "gfx1036")), ("gfx1200", "gfx1036")),
], ids=["one card off", "one that is not here", "no driver", "every card"])
def test_a_toolkit_serves_the_chosen_architectures_the_strongest_card_first(
        architectures, driver, expected):
    """Check that a GPU at off no longer decides which release is installed."""
    assert served_hardware(architectures, driver).targets == expected


@pytest.mark.small
def test_no_architecture_and_no_driver_leave_nothing_to_serve():
    """Check that nothing is installed on a guess."""
    assert served_hardware((), None) is None
