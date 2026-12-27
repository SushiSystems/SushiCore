# consumer_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What the package rules read of the build tree that links the packages."""

from __future__ import annotations

from typing import Protocol

from ...build_purpose import Purpose


class IConsumerTree(Protocol):
    """One build tree of a consumer, as far as its choice of packages goes.

    The tree type of a CLI satisfies this with string enums, so it needs no adapter.
    """

    @property
    def build_type(self) -> str:
        """Return the build type of the tree, such as ``release``, in any casing."""
        ...

    @property
    def sanitizer(self) -> str | None:
        """Return the word ``--sanitize`` takes for the tree; ``none`` and None are a plain one."""
        ...

    @property
    def distributed(self) -> bool:
        """Report whether the tree is built with the distributed layer of its project."""
        ...

    @property
    def purpose(self) -> Purpose:
        """Return the machines the tree is built for."""
        ...
