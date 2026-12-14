# python.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies Python roots, module aliases, dynamic-import guards and private-symbol AST proofs."""

from __future__ import annotations

import ast
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule, PythonPrivateDef

K_ROOT_NAMES = frozenset({"__init__.py", "__main__.py", "conftest.py", "setup.py", "manage.py", "wsgi.py", "asgi.py"})
K_DYNAMIC_BUILTINS = frozenset({"globals", "locals", "vars", "eval", "exec"})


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


def _has_dynamic_namespace(tree: ast.Module) -> bool:
    """Reports whether the AST uses globals(), locals(), vars(), eval(), exec() or getattr on sys.modules."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in K_DYNAMIC_BUILTINS:
                return True
            if isinstance(node.func, ast.Name) and node.func.id == "getattr" and node.args:
                first = node.args[0]
                if isinstance(first, ast.Subscript) and isinstance(first.value, ast.Attribute):
                    if first.value.attr == "modules":
                        return True
    return False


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


def _private_candidates(tree: ast.Module) -> list[tuple[int, str]]:
    """Returns top-level undecorated module-private (line, name) definitions."""
    found: list[tuple[int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name.startswith("_") and not node.name.startswith("__") and not node.decorator_list:
                found.append((node.lineno, node.name))
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id.startswith("_") and not target.id.startswith("__") and target.id != "_":
                found.append((node.lineno, target.id))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
            if name.startswith("_") and not name.startswith("__") and name != "_":
                found.append((node.lineno, name))
    return found


def _local_references(tree: ast.Module) -> tuple[set[str], set[str]]:
    """Returns referenced identifier/attribute names and all string constants in the AST."""
    referenced: set[str] = set()
    strings: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            referenced.add(node.id)
        elif isinstance(node, ast.Attribute):
            referenced.add(node.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            strings.add(node.value)
    return referenced, strings


@final
class PythonAdapter:
    """Identifies Python entry points, module aliases and provably unused private definitions."""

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

    def extract_python_privates(
        self, entry: FileEntry, text: str,
    ) -> tuple[PythonPrivateDef, ...]:
        """Returns module-private definitions that have zero local references in the AST."""
        if not entry.rel_path.endswith(".py"):
            return ()
        if entry.rel_path.startswith("tests/") or "/tests/" in entry.rel_path:
            return ()
        if "_" not in text:
            return ()
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return ()
        if _has_dynamic_namespace(tree):
            return ()
        candidates = _private_candidates(tree)
        if not candidates:
            return ()
        referenced, strings = _local_references(tree)
        unused: list[PythonPrivateDef] = []
        for line, name in candidates:
            if name in referenced:
                continue
            if any(name in literal for literal in strings):
                continue
            unused.append(PythonPrivateDef(entry.file_id, entry.abs_path, line, name))
        return tuple(unused)
