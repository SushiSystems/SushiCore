# check_unlinked.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks a repository for provably unlinked files, docs, Unity metas and private Python symbols.

Usage: python -m sushicore.tools.unlinked.check_unlinked [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

from sushicore.tools.checking.checker import Checker, Issue, run
from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.git_source import GitFileSource
from sushicore.tools.unlinked.model import RepoIndex
from sushicore.tools.unlinked.proof import (
    orphan_unity_metas,
    unlinked_cpp_headers,
    unlinked_docs,
    unlinked_files,
    unwired_cpp_headers,
    unused_python_privates,
)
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
            indices.append(build_index(path, source, adapters, extra_roots, is_closed))
    return indices


def rule_unlinked_file(index: RepoIndex) -> Iterator[Issue]:
    """Yields an issue for each non-root file with zero external references or glob matches."""
    for entry in unlinked_files(index):
        yield Issue(entry.abs_path, 1, f"unlinked file: no other file references {entry.rel_path}")


def rule_unlinked_doc(index: RepoIndex) -> Iterator[Issue]:
    """Yields an issue for each non-root docs page that no other file links or names."""
    for entry in unlinked_docs(index):
        yield Issue(entry.abs_path, 1, f"unlinked doc: no other file references {entry.rel_path}")


def rule_orphan_unity_meta(index: RepoIndex) -> Iterator[Issue]:
    """Yields an issue for each Unity .meta file whose target is neither listed nor on disk."""
    for entry in orphan_unity_metas(index):
        if entry.abs_path.with_suffix("").exists():
            continue
        yield Issue(entry.abs_path, 1, f"orphan Unity meta: target of {entry.rel_path} does not exist")


def rule_unlinked_cpp_header(index: RepoIndex) -> Iterator[Issue]:
    """Yields an issue for each closed-scope C++ header with zero external or test includers."""
    for entry in unlinked_cpp_headers(index):
        yield Issue(entry.abs_path, 1, f"unlinked C++ header: no production or test file includes {entry.rel_path}")


def rule_unused_python_private(index: RepoIndex) -> Iterator[Issue]:
    """Yields an issue for each module-private Python definition unused locally and across the repo."""
    for item in unused_python_privates(index):
        yield Issue(item.path, item.line, f"unused private symbol: {item.name} is never referenced")


def report_unwired_cpp_header(index: RepoIndex) -> Iterator[Issue]:
    """Yields a report item for each non-double C++ header included only by tests and never production."""
    for entry in unwired_cpp_headers(index):
        yield Issue(entry.abs_path, 1, f"unwired C++ header: included only by tests, never by production code")


K_CHECKER = Checker(
    description="Checks for provably unlinked files, docs, Unity metas, C++ headers and private Python symbols.",
    collect=collect,
    rules={
        "rule_unlinked_file": rule_unlinked_file,
        "rule_unlinked_doc": rule_unlinked_doc,
        "rule_orphan_unity_meta": rule_orphan_unity_meta,
        "rule_unlinked_cpp_header": rule_unlinked_cpp_header,
        "rule_unused_python_private": rule_unused_python_private,
    },
    reports={
        "report_unwired_cpp_header": report_unwired_cpp_header,
    },
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
