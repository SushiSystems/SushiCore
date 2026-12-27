# test_characteristic_names.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the names a device program and a reader agree on."""

from __future__ import annotations

import pytest

from sushicore.hardware_report.record.characteristic_names import K_REAL_DTYPES, CharacteristicName

pytestmark = pytest.mark.small


def test_the_names_are_the_ones_of_the_format():
    """Keeps every name of the published format, since files hold them."""
    assert {name.value for name in CharacteristicName} == {
        "compute", "matrix_compute", "copy_bandwidth", "read_bandwidth", "access_latency", "launch",
        "round_trip", "upload", "download", "product_rate"}


def test_a_complex_type_computes_in_its_real_type():
    """Maps each complex type to the type of its parts."""
    assert (K_REAL_DTYPES["COMPLEX32"], K_REAL_DTYPES["COMPLEX64"]) == ("FLOAT32", "FLOAT64")
