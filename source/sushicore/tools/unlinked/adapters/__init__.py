# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Registers the built-in ecosystem adapters for the unlinked checker."""

from __future__ import annotations

from sushicore.tools.unlinked.adapters.cmake_cpp import CmakeCppAdapter
from sushicore.tools.unlinked.adapters.js_ts import JsTsAdapter
from sushicore.tools.unlinked.adapters.python import PythonAdapter
from sushicore.tools.unlinked.adapters.rust import RustAdapter
from sushicore.tools.unlinked.adapters.unity_cs import UnityCsAdapter
from sushicore.tools.unlinked.adapters.universal import UniversalAdapter
from sushicore.tools.unlinked.protocols import EcosystemAdapter


def default_adapters() -> tuple[EcosystemAdapter, ...]:
    """Returns the built-in ecosystem adapters in evaluation order."""
    return (
        UniversalAdapter(),
        CmakeCppAdapter(),
        PythonAdapter(),
        JsTsAdapter(),
        UnityCsAdapter(),
        RustAdapter(),
    )
