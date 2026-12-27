# characteristic_names.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the properties a device program measures and the element types it measures them at."""

from __future__ import annotations

from enum import StrEnum


class CharacteristicName(StrEnum):
    """Names each measured property; a reader passes over a name it does not know."""

    COMPUTE = "compute"
    MATRIX_COMPUTE = "matrix_compute"
    COPY_BANDWIDTH = "copy_bandwidth"
    READ_BANDWIDTH = "read_bandwidth"
    ACCESS_LATENCY = "access_latency"
    LAUNCH = "launch"
    ROUND_TRIP = "round_trip"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    PRODUCT_RATE = "product_rate"


#: The real element type each benchmarked element type computes in.
K_REAL_DTYPES = {
    "HALF": "HALF",
    "FLOAT32": "FLOAT32",
    "FLOAT64": "FLOAT64",
    "COMPLEX32": "FLOAT32",
    "COMPLEX64": "FLOAT64",
}

#: The real element types from the narrowest to the widest; a kernel may compute in a wider one.
K_WIDENING = ("HALF", "FLOAT32", "FLOAT64")
