# file_digest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The record of one file a release carries."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FileDigest:
    """Names one file of a release, its size and the SHA-256 of its bytes.

    Attributes:
        path: The file's path under the release root, with `/` separators.
        sha256: The digest as 64 lower-case hexadecimal characters.
        size: The file's size in bytes.
    """

    path: str
    sha256: str
    size: int
