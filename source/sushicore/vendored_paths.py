# vendored_paths.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Owns the list of vendored folder names and matches a repository path against it."""

from __future__ import annotations

from pathlib import PurePosixPath

K_VENDORED_SEGMENTS = frozenset({"third_party", "thirdparty", "third-party", "vendor", "external"})


def is_vendored_path(rel_path: str) -> bool:
    """Reports whether a directory segment of rel_path names a vendored folder, ignoring case."""
    return any(part.lower() in K_VENDORED_SEGMENTS for part in PurePosixPath(rel_path).parts[:-1])
