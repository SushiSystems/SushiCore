# windows_image.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds the smallest Windows image that has an import table."""

from __future__ import annotations

import struct
from collections.abc import Sequence

K_PE = 0x40
K_SECTION_AT = 0x200
K_LOADED_AT = 0x1000


def image_importing(names: Sequence[str]) -> bytes:
    """Returns a 64-bit image of one section whose import table lists *names*."""
    table_size = 20 * (len(names) + 1)
    table, texts = b"", b""
    for name in names:
        table += struct.pack("<12xI4x", K_LOADED_AT + table_size + len(texts))
        texts += name.encode() + b"\0"
    body = table + bytes(20) + texts
    image = bytearray(K_SECTION_AT)
    image[:2] = b"MZ"
    struct.pack_into("<I", image, 0x3C, K_PE)
    image[K_PE:K_PE + 4] = b"PE\0\0"
    struct.pack_into("<2xH12xH", image, K_PE + 4, 1, 240)
    optional = K_PE + 24
    struct.pack_into("<H", image, optional, 0x20B)
    struct.pack_into("<I", image, optional + 112 + 8, K_LOADED_AT)
    struct.pack_into("<8xIIII", image, optional + 240, len(body), K_LOADED_AT, len(body), K_SECTION_AT)
    return bytes(image) + body
