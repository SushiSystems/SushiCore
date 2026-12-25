# test_toolchain_service.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a toolchain request lists by default and cannot be changed."""

import dataclasses

import pytest

from sushicore.command_surface.toolchain_service import ToolchainRequest

pytestmark = pytest.mark.small


def test_toolchain_request_by_default_names_none():
    assert ToolchainRequest().name is None


def test_toolchain_request_cannot_be_changed_by_the_service():
    request = ToolchainRequest(name="oneapi")
    with pytest.raises(dataclasses.FrozenInstanceError):
        request.name = "intel-llvm"
