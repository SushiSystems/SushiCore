# python.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies Python roots, module aliases and dynamic-import guards."""

from __future__ import annotations

import ast
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule

K_ROOT_NAMES = frozenset({"__init__.py", "__main__.py", "conftest.py", "setup.py", "manage.py", "wsgi.py", "asgi.py"})


def _dotted_aliases(rel_path: str) -> tuple[tuple[str, str], ...]:
    """Returns dotted Python module names for a .py path."""
    posix = PurePosixPath(rel_path).with_suffix("")
    parts = list(posix.parts)
    if parts and parts[0] in ("source", "src"):
        parts = parts[1:]
    if not parts:
        return ()
    aliases = [(rel_path, ".".join(parts))]
    if len(parts) >= 2:
        aliases.append((rel_path, ".".join(parts[-2:])))
    return tuple(aliases)




def _has_dynamic_module_discovery(tree: ast.Module) -> bool:
    """Reports whether the AST discovers sibling Python modules via pkgutil or dynamic importlib."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("iter_modules", "walk_packages"):
            return True
        if isinstance(node.func, ast.Attribute) and node.func.attr == "import_module":
            if node.args and not isinstance(node.args[0], ast.Constant):
                return True
    return False






@final
class PythonAdapter:
    """Identifies Python entry points, module aliases and folders whose modules are found at run time."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports whether the repository contains Python files or pyproject.toml."""
        return any(path == "pyproject.toml" or path.endswith(".py") for path in paths)

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether a Python file is a package entry point, test or config file."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        if posix.name in K_ROOT_NAMES:
            return True
        if posix.suffix == ".py" and (posix.name.startswith("test_") or posix.name.endswith("_test.py")):
            return True
        if rel.startswith("tests/") or "/tests/" in rel:
            return True
        if posix.name in ("pyproject.toml", "setup.cfg", "pytest.ini", "tox.ini"):
            return True
        return False

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Returns dotted module name aliases for Python source files."""
        if not entry.rel_path.endswith(".py"):
            return ()
        return _dotted_aliases(entry.rel_path)

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Returns no extra globs beyond universal glob extraction."""
        return ()

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Marks the parent directory opaque when a Python file uses dynamic module discovery."""
        if not entry.rel_path.endswith(".py"):
            return ()
        if "iter_modules" not in text and "walk_packages" not in text and "import_module" not in text:
            return ()
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return ()
        if not _has_dynamic_module_discovery(tree):
            return ()
        base = PurePosixPath(entry.rel_path).parent.as_posix()
        return ("" if base == "." else base,)
