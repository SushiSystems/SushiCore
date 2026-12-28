# test_compiler_identity.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the compiler identity still answers under its former module."""

from __future__ import annotations

import pytest

from sushicore.provision.gpu import compiler_identity as former
from sushicore.provision.toolchains import compiler_identity


pytestmark = pytest.mark.small


def test_the_former_module_hands_on_the_reader_with_a_warning():
    """Returns the function of the new module and names that module in the warning."""
    with pytest.warns(DeprecationWarning, match="sushicore.provision.toolchains.compiler_identity"):
        reader = former.read_intel_llvm_commit
    assert reader is compiler_identity.read_intel_llvm_commit
