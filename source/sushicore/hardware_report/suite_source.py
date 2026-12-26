# suite_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares what a command line tells the report commands about its benchmarks."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from .collect.suite import BenchSuite


class SuiteSource(Protocol):
    """Names the benchmarks of one project and where their reports go."""

    def suite(self, tree: str | None) -> BenchSuite:
        """Returns the suite built in *tree*, or in the default benchmark tree for None.

        Raises:
            SushiCoreError: There is no such tree, or its benchmarks are not built.
        """
        ...

    def plugins(self) -> Sequence[Path]:
        """Returns the libraries the programs load by name while they run."""
        ...

    def notices(self) -> Mapping[str, Path]:
        """Returns the licence and notice files of a kit, each by its path below the kit's folder."""
        ...

    def folder(self) -> Path:
        """Returns the folder reports, pages and kits are written to."""
        ...
