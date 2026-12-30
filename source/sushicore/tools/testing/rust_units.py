# rust_units.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the files of a Rust crate that need a test file of their own.

A test of a crate reaches what the crate makes public and nothing else. A private file, one that only
declares modules and one whose types have no function body are tested through the public files that
use them.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from pathlib import Path

K_LIBRARY_ROOT = "lib.rs"
K_PROGRAM_ROOT = "main.rs"
K_LINE_COMMENT = re.compile(r"//[^\n]*")
K_MODULE = re.compile(r"^[ \t]*(pub(?:\([^)]*\))?\s+)?mod\s+(\w+)\s*;", re.MULTILINE)
K_EXPORT = re.compile(r"^[ \t]*pub\s+use\s+([^;]+);", re.MULTILINE)
K_FUNCTION = re.compile(r"\bfn\s+\w+")
K_WORD = re.compile(r"\w+")


def reachable_files(sources: Mapping[Path, str]) -> frozenset[Path]:
    """Returns, of Rust files given with their text, those with a function a test can reach.

    A program has no public surface, so every module of it counts as reached.
    """
    code = {path: K_LINE_COMMENT.sub("", text) for path, text in sources.items()}
    reached: set[Path] = set()
    for root in code:
        if root.name in (K_LIBRARY_ROOT, K_PROGRAM_ROOT):
            reached.update(_below(code, root, root.parent, root.name == K_PROGRAM_ROOT))
    return frozenset(path for path in reached if _holds_a_body(code[path]))


def _below(code: Mapping[Path, str], file: Path, folder: Path, is_program: bool) -> Iterator[Path]:
    """Yields each file whose module *file* makes public, with those below it.

    Args:
        folder: The folder that holds the modules *file* declares.
        is_program: Whether every declared module counts, public or not.
    """
    for name in _public_modules(code[file], is_program):
        for child in (folder / f"{name}.rs", folder / name / "mod.rs"):
            if child in code:
                yield child
                yield from _below(code, child, folder / name, is_program)


def _public_modules(text: str, is_program: bool) -> list[str]:
    """Returns the modules a file declares that are public, or that it exports a name from."""
    exported = {word for path in K_EXPORT.findall(text) for word in K_WORD.findall(path)}
    return [name for visibility, name in K_MODULE.findall(text)
            if is_program or visibility.strip() == "pub" or name in exported]


def _holds_a_body(text: str) -> bool:
    """Returns whether a file holds a function that is more than a signature."""
    return any(_opens_a_body(text, match.end()) for match in K_FUNCTION.finditer(text))


def _opens_a_body(text: str, after_name: int) -> bool:
    """Returns whether the signature that goes on at *after_name* ends in a body."""
    depth = 0
    for index in range(after_name, len(text)):
        char = text[index]
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif depth == 0 and char in "{;":
            return char == "{"
    return False
