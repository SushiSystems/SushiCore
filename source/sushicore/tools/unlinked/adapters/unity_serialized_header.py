# unity_serialized_header.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads where the object data of a binary Unity serialized file starts, and the GUID bytes before it."""

from __future__ import annotations

import struct

K_HEADER_BYTES = 48
K_FIRST_VERSION = 9
K_WIDE_HEADER_VERSION = 22
K_LAST_VERSION = 64
K_GUID_BYTES = 16


def data_offset(header: bytes) -> int | None:
    """Returns the offset of the object data a serialized-file header names, or None for another format.

    Versions 9 to 21 keep a 32-bit big-endian offset at byte 12; version 22 and later a 64-bit one
    at byte 32. The type tree and the table of external GUIDs lie before that offset.
    """
    if len(header) < K_HEADER_BYTES:
        return None
    version = struct.unpack(">I", header[8:12])[0]
    if not K_FIRST_VERSION <= version <= K_LAST_VERSION:
        return None
    if version >= K_WIDE_HEADER_VERSION:
        return struct.unpack(">Q", header[32:40])[0]
    return struct.unpack(">I", header[12:16])[0]


def guid_key(guid_hex: str) -> bytes:
    """Returns the 16 bytes a serialized file stores for a .meta GUID: each byte's two hex digits swapped."""
    return bytes(int(guid_hex[index + 1] + guid_hex[index], 16) for index in range(0, 2 * K_GUID_BYTES, 2))


def referenced_keys(metadata: bytes, keys: frozenset[bytes]) -> frozenset[bytes]:
    """Returns the keys that occur in the metadata bytes, at any offset."""
    return frozenset(
        metadata[start:start + K_GUID_BYTES]
        for start in range(len(metadata) - K_GUID_BYTES + 1)
        if metadata[start:start + K_GUID_BYTES] in keys
    )
