# cmake_cpp.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies C++ and CMake roots, glob extraction and dynamic-glob guards."""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule, PythonPrivateDef

K_CPP_EXTS = frozenset({".hpp", ".h", ".hxx", ".hh", ".cpp", ".cc", ".cxx", ".c", ".cu", ".inl"})
K_ENTRY_NAMES = frozenset({"CMakeLists.txt", "main.cpp", "main.cc", "main.c"})
K_ROOT_PREFIXES = ("include/", "tests/", "test/", "benchmarks/", "bench/", "examples/", "example/", "samples/")
K_GLOB_CALL_RE = re.compile(r"file\s*\(\s*GLOB(?:_RECURSE)?\s+[^)]+\)", re.IGNORECASE | re.DOTALL)
K_TOKEN_RE = re.compile(r'"([^"]+)"|([^\s()]+)')
K_CMAKE_FLAGS = frozenset({
    "GLOB", "GLOB_RECURSE", "LIST_DIRECTORIES", "CONFIGURE_DEPENDS",
    "RELATIVE", "FOLLOW_SYMLINKS", "TRUE", "FALSE", "ON", "OFF",
})


@final
class CmakeCppAdapter:
    """Identifies C++ public headers, CMake globs and unresolved dynamic CMake trees."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports whether the repository contains CMake or C/C++ files."""
        return any(
            PurePosixPath(path).name == "CMakeLists.txt"
            or PurePosixPath(path).suffix.lower() in K_CPP_EXTS
            for path in paths
        )

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether a C++/CMake file is a public header, build root or test entry."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        if posix.name in K_ENTRY_NAMES:
            return True
        if rel.startswith(K_ROOT_PREFIXES) or "/include/" in rel or "/tests/" in rel:
            return True
        return False

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Returns module-relative include/source suffix aliases for C++ files."""
        rel = entry.rel_path
        if PurePosixPath(rel).suffix.lower() not in K_CPP_EXTS:
            return ()
        aliases: list[tuple[str, str]] = []
        for marker in ("/source/", "/src/", "/detail/"):
            if marker in rel:
                suffix = rel.split(marker, 1)[1]
                aliases.append((rel, suffix))
        return tuple(aliases)

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Extracts static glob patterns from CMake file(GLOB ...) calls."""
        posix = PurePosixPath(entry.rel_path)
        if posix.name != "CMakeLists.txt" and posix.suffix.lower() != ".cmake":
            return ()
        base = posix.parent.as_posix()
        base = "" if base == "." else base
        rules: list[GlobRule] = []
        for call in K_GLOB_CALL_RE.finditer(text):
            tokens = [m.group(1) or m.group(2) for m in K_TOKEN_RE.finditer(call.group(0))]
            for token in tokens[2:]:
                cleaned = token.replace("${CMAKE_CURRENT_SOURCE_DIR}/", "").replace("${CMAKE_CURRENT_LIST_DIR}/", "")
                if cleaned.upper() in K_CMAKE_FLAGS or "$" in cleaned:
                    continue
                if "*" in cleaned:
                    rules.append(GlobRule(base, cleaned.lstrip("./")))
        return tuple(rules)

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Marks a CMake directory opaque when a GLOB pattern depends on an unresolved variable."""
        posix = PurePosixPath(entry.rel_path)
        if posix.name != "CMakeLists.txt" and posix.suffix.lower() != ".cmake":
            return ()
        for call in K_GLOB_CALL_RE.finditer(text):
            tokens = [m.group(1) or m.group(2) for m in K_TOKEN_RE.finditer(call.group(0))]
            for token in tokens[2:]:
                cleaned = token.replace("${CMAKE_CURRENT_SOURCE_DIR}/", "").replace("${CMAKE_CURRENT_LIST_DIR}/", "")
                if "$" in cleaned and "*" in cleaned:
                    base = posix.parent.as_posix()
                    return ("" if base == "." else base,)
        return ()

    def extract_python_privates(
        self, entry: FileEntry, text: str,
    ) -> tuple[PythonPrivateDef, ...]:
        """Returns no Python private definitions for C++ files."""
        return ()
