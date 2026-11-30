# signing.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The interfaces of what signs a release manifest and what checks the signature."""

from __future__ import annotations

from typing import Protocol


class ReleaseSigner(Protocol):
    """Signs the bytes of a release manifest."""

    def sign(self, payload: bytes) -> bytes:
        """Returns the signature of *payload*."""
        ...


class ReleaseVerifier(Protocol):
    """Checks a signature against the key of one publisher."""

    def is_signed_by_publisher(self, payload: bytes, signature: bytes) -> bool:
        """Reports whether *signature* is the publisher's signature of *payload*."""
        ...
