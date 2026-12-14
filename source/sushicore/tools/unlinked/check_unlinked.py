# check_unlinked.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks a repository for provably unlinked files, docs, C++ headers and private Python symbols.

Usage: python -m sushicore.tools.unlinked.check_unlinked [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

from sushicore.tools.checking.checker import Checker, Issue, run
from sushicore.tools.unlinked.adapters import (
    default_adapters,
    default_collectors,
    default_reports,
    default_rules,
)
from sushicore.tools.unlinked.git_source import GitFileSource
from sushicore.tools.unlinked.model import RepoIndex
from sushicore.tools.unlinked.proof import unlinked_docs, unlinked_files
from sushicore.tools.unlinked.protocols import StackRule
from sushicore.tools.unlinked.scanner import build_index


def _literal_or_default(node: ast.expr, default: object) -> object:
    """Evaluates a literal AST expression or returns default when it is not a literal."""
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError):
        return default


def _repo_settings(root: Path) -> tuple[tuple[str, ...], bool]:
    """Reads K_UNLINKED_ROOTS and K_CLOSED statically from root/tools/settings.py when present."""
    settings_file = root / "tools" / "settings.py"
    if not settings_file.is_file():
        return (), False
    try:
        tree = ast.parse(settings_file.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError):
        return (), False
    extra_roots: tuple[str, ...] = ()
    is_closed = False
    for node in tree.body:
        target_name: str | None = None
        value_node: ast.expr | None = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target_name, value_node = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target_name, value_node = node.target.id, node.value
        if target_name is None or value_node is None:
            continue
        if target_name == "K_CLOSED":
            is_closed = bool(_literal_or_default(value_node, False))
        elif target_name == "K_UNLINKED_ROOTS":
            raw = _literal_or_default(value_node, ())
            if isinstance(raw, (tuple, list, set, frozenset)):
                extra_roots = tuple(str(item) for item in raw)
    return extra_roots, is_closed


def collect(paths: list[Path]) -> Iterable[RepoIndex]:
    """Builds one RepoIndex per given repository directory."""
    adapters = default_adapters()
    indices: list[RepoIndex] = []
    for path in paths:
        if path.is_dir():
            source = GitFileSource(path)
            extra_roots, is_closed = _repo_settings(path)
            indices.append(build_index(path, source, adapters, default_collectors(), extra_roots, is_closed))
    return indices


def rule_unlinked_file(index: RepoIndex) -> Iterator[Issue]:
    """Yields an issue for each non-root file with zero external references or glob matches."""
    for entry in unlinked_files(index):
        yield Issue(entry.abs_path, 1, f"unlinked file: no other file references {entry.rel_path}")


def rule_unlinked_doc(index: RepoIndex) -> Iterator[Issue]:
    """Yields an issue for each non-root docs page that no other file links or names."""
    for entry in unlinked_docs(index):
        yield Issue(entry.abs_path, 1, f"unlinked doc: no other file references {entry.rel_path}")


def _as_rule(stack_rule: StackRule) -> Callable[[RepoIndex], Iterator[Issue]]:
    """Wraps a stack rule as a checker rule that yields issues."""
    def rule(index: RepoIndex) -> Iterator[Issue]:
        """Yields one issue per finding of the stack rule."""
        for finding in stack_rule.findings(index):
            yield Issue(finding.path, finding.line, finding.message)
    rule.__doc__ = type(stack_rule).__doc__
    return rule


K_CHECKER = Checker(
    description="Checks for provably unlinked files, docs, C++ headers and private Python symbols; a Unity project is left out.",
    collect=collect,
    rules={
        "rule_unlinked_file": rule_unlinked_file,
        "rule_unlinked_doc": rule_unlinked_doc,
        **{stack_rule.name: _as_rule(stack_rule) for stack_rule in default_rules()},
    },
    reports={stack_rule.name: _as_rule(stack_rule) for stack_rule in default_reports()},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
