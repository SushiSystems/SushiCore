# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Registers the built-in ecosystem adapters, stack fact collectors and stack rules of the unlinked checker."""

from __future__ import annotations

from sushicore.tools.unlinked.adapters.cmake_cpp import CmakeCppAdapter
from sushicore.tools.unlinked.adapters.cpp_include_collector import IncludeCollector
from sushicore.tools.unlinked.adapters.js_ts import JsTsAdapter
from sushicore.tools.unlinked.adapters.orphan_unity_meta_rule import OrphanUnityMetaRule
from sushicore.tools.unlinked.adapters.python import PythonAdapter
from sushicore.tools.unlinked.adapters.python_private_collector import (
    PythonPrivateCollector,
    contract_private_names,
)
from sushicore.tools.unlinked.adapters.rust import RustAdapter
from sushicore.tools.unlinked.adapters.unity_binary_reference_collector import UnityBinaryReferenceCollector
from sushicore.tools.unlinked.adapters.unity_cs import UnityCsAdapter
from sushicore.tools.unlinked.adapters.unity_type_discovery_collector import UnityTypeDiscoveryCollector
from sushicore.tools.unlinked.adapters.universal import UniversalAdapter
from sushicore.tools.unlinked.adapters.unlinked_cpp_header_rule import UnlinkedCppHeaderRule
from sushicore.tools.unlinked.adapters.unused_python_private_rule import UnusedPythonPrivateRule
from sushicore.tools.unlinked.adapters.unwired_cpp_header_report import UnwiredCppHeaderReport
from sushicore.tools.unlinked.protocols import EcosystemAdapter, FactCollector, StackRule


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


def default_collectors() -> tuple[FactCollector, ...]:
    """Returns a fresh collector of each stack's facts, one set per scan."""
    return (
        IncludeCollector(),
        PythonPrivateCollector(contract_private_names()),
        UnityBinaryReferenceCollector(),
        UnityTypeDiscoveryCollector(),
    )


def default_rules() -> tuple[StackRule, ...]:
    """Returns the stack rules that fail a repository."""
    return (
        OrphanUnityMetaRule(),
        UnlinkedCppHeaderRule(),
        UnusedPythonPrivateRule(),
    )


def default_reports() -> tuple[StackRule, ...]:
    """Returns the stack rules that only report."""
    return (UnwiredCppHeaderReport(),)
