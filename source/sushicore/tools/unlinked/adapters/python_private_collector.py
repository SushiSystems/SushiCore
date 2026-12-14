# python_private_collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gathers module-private Python definitions that their own module never uses."""

from __future__ import annotations

import ast
import importlib.util
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, RepoIndex, StackFacts

K_FACTS_KEY = "python_privates"
K_DYNAMIC_BUILTINS = frozenset({"globals", "locals", "vars", "eval", "exec"})
#: The sushicore modules whose protocols read a consumer module's private names by attribute.
K_CONTRACT_MODULES = ("sushicore.diag",)


@final
@dataclass(frozen=True, slots=True)
class PythonPrivateDef:
    """Holds one module-private Python definition that its own module never uses."""

    file_id: int
    path: Path
    line: int
    name: str


@final
@dataclass(frozen=True, slots=True)
class PythonPrivates:
    """Holds the unused private definitions and the private names a protocol declares."""

    definitions: tuple[PythonPrivateDef, ...]
    protocol_names: frozenset[str]


def _is_private(name: str) -> bool:
    """Reports whether a name is module-private: one leading underscore, not a dunder, not `_`."""
    return name.startswith("_") and not name.startswith("__") and name != "_"


def _has_dynamic_namespace(tree: ast.Module) -> bool:
    """Reports whether the AST uses globals(), locals(), vars(), eval(), exec() or getattr on sys.modules."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        if node.func.id in K_DYNAMIC_BUILTINS:
            return True
        if node.func.id == "getattr" and node.args:
            first = node.args[0]
            if isinstance(first, ast.Subscript) and isinstance(first.value, ast.Attribute):
                if first.value.attr == "modules":
                    return True
    return False


def _private_candidates(tree: ast.Module) -> list[tuple[int, str]]:
    """Returns top-level undecorated module-private (line, name) definitions."""
    found: list[tuple[int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if _is_private(node.name) and not node.decorator_list:
                found.append((node.lineno, node.name))
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and _is_private(target.id):
                found.append((node.lineno, target.id))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if _is_private(node.target.id):
                found.append((node.lineno, node.target.id))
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


def protocol_private_names(tree: ast.Module) -> frozenset[str]:
    """Returns the private attribute names the Protocol classes of a module declare."""
    names: set[str] = set()
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        bases = {base.id if isinstance(base, ast.Name) else getattr(base, "attr", "") for base in node.bases}
        if "Protocol" not in bases:
            continue
        for item in node.body:
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name) and _is_private(item.target.id):
                names.add(item.target.id)
    return frozenset(names)


@lru_cache(maxsize=1)
def contract_private_names() -> frozenset[str]:
    """Returns the private names the protocols of K_CONTRACT_MODULES read, parsed without importing them."""
    names: set[str] = set()
    for module in K_CONTRACT_MODULES:
        spec = importlib.util.find_spec(module)
        if spec is None or spec.origin is None:
            continue
        try:
            names |= protocol_private_names(ast.parse(Path(spec.origin).read_text(encoding="utf-8")))
        except (OSError, SyntaxError):
            continue
    return frozenset(names)


@final
class PythonPrivateCollector:
    """Records the private definitions each Python module leaves unused, and the protocols' private names."""

    def __init__(self, contract_names: frozenset[str] = frozenset()) -> None:
        """Starts empty; contract_names are private names another package reads by attribute."""
        self._definitions: list[PythonPrivateDef] = []
        self._protocol_names: set[str] = set(contract_names)

    @property
    def key(self) -> str:
        """Names the facts in RepoIndex.facts."""
        return K_FACTS_KEY

    def observe(self, entry: FileEntry, text: str | None, is_whole: bool) -> None:
        """Parses a whole non-test Python file and records what it defines privately and never uses."""
        rel_path = entry.rel_path
        if text is None or not is_whole or PurePosixPath(rel_path).suffix != ".py":
            return
        if rel_path.startswith("tests/") or "/tests/" in rel_path or "_" not in text:
            return
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return
        self._protocol_names |= protocol_private_names(tree)
        if _has_dynamic_namespace(tree):
            return
        candidates = _private_candidates(tree)
        if not candidates:
            return
        referenced, strings = _local_references(tree)
        for line, name in candidates:
            if name in referenced or any(name in literal for literal in strings):
                continue
            self._definitions.append(PythonPrivateDef(entry.file_id, entry.abs_path, line, name))

    def facts(self) -> StackFacts:
        """Returns the unused private definitions and the protocol names."""
        return StackFacts(data=PythonPrivates(tuple(self._definitions), frozenset(self._protocol_names)))


def python_privates_of(index: RepoIndex) -> PythonPrivates:
    """Returns the index's Python private facts, empty when the collector did not run."""
    found = index.facts_of(K_FACTS_KEY)
    return found if isinstance(found, PythonPrivates) else PythonPrivates((), frozenset())
