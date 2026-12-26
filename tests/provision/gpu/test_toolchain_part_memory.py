# test_toolchain_part_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the in-memory toolchain part."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.gpu.toolchain_part import ToolchainPart
from sushicore.provision.gpu.toolchain_part_memory import InMemoryToolchainPart
from sushicore.provision.gpu.toolkit_vendor import ToolkitSourceError

pytestmark = pytest.mark.small


def test_it_is_installed_where_it_was_installed():
    """Answers for one toolchain and not for another."""
    part = InMemoryToolchainPart("libraries")
    part.install(Path("a"))

    assert isinstance(part, ToolchainPart)
    assert (part.is_installed(Path("a")), part.is_installed(Path("b"))) == (True, False)


def test_a_part_told_to_fail_is_not_installed():
    """Raises the error it was given."""
    part = InMemoryToolchainPart(fail_with=ToolkitSourceError("offline"))

    with pytest.raises(ToolkitSourceError, match="offline"):
        part.install(Path("a"))

    assert not part.is_installed(Path("a"))
