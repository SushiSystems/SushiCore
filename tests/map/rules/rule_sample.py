# rule_sample.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs one rule over a repository held in memory."""

from __future__ import annotations

from collections.abc import Iterable

from sushicore.map.finding import Finding, FindingRule

from ..sample_repository import evidence_of


def library(name: str, needs: str = "", folder: str = "modules") -> dict[str, str]:
    """Returns the build file of a library called *name* that declares *needs*."""
    depends = f" PUBLIC_DEPENDS {needs}" if needs else ""
    return {f"{folder}/{name}/CMakeLists.txt": f"acme_add_module(NAME {name}{depends})\n"}


def found(
    rule: FindingRule, contents: dict[str, str], commits: Iterable[frozenset[str]] = ()
) -> list[Finding]:
    """Returns what *rule* finds in the files *contents* changed by *commits*."""
    return list(rule.find(evidence_of(contents, commits)))
