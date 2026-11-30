# errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The failures a release manifest reports as one line."""

from __future__ import annotations

from ..errors import SushiCoreError


class ReleaseManifestError(SushiCoreError):
    """Reports a release manifest that cannot be read, written or trusted."""
