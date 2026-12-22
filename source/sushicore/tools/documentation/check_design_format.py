# check_design_format.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks the design documents of a repository against the design format of the documentation skill, through the tooling package.

Usage: python -m sushicore.tools.documentation.check_design_format [repository root] [--report] [--rule NAME]

The rules are those of `design check` in the tooling package's design module that read one document's frame.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.documentation.tooling_bridge import design_rule, read_design  # noqa: E402

K_DELEGATED = ("sections", "status_length", "phase_table", "no_commit_hashes", "no_execution_record")


@dataclass(frozen=True, slots=True)
class Repository:
    """Holds the root of one repository and what the design rules found in its documents."""

    root: Path
    design: Mapping[str, tuple[Issue, ...]] | None = None


def collect(paths: list[Path]) -> Iterable[Repository]:
    """Returns each given folder that holds a docs/design tree."""
    return [
        Repository(path, read_design(path, K_DELEGATED))
        for path in paths if (path / "docs" / "design").is_dir()
    ]


K_CHECKER = Checker(
    description="Checks the design documents against the design format of the documentation skill.",
    collect=collect,
    rules={f"rule_{name}": design_rule(name, name == K_DELEGATED[0]) for name in K_DELEGATED},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
