# rust.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies Rust crate roots and mod.rs directory aliases."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule, PythonPrivateDef

K_RUST_ROOT_NAMES = frozenset({"lib.rs", "main.rs", "build.rs", "Cargo.toml", "Cargo.lock"})
K_RUST_ROOT_PREFIXES = ("src/bin/", "tests/", "benches/", "examples/")


@final
class RustAdapter:
    """Identifies Rust crate entry points and mod.rs parent-directory module names."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports whether the repository contains Cargo.toml or Rust source files."""
        return any(path == "Cargo.toml" or path.endswith(".rs") for path in paths)

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether a Rust file is a crate root, binary, test, bench or example."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        if posix.name in K_RUST_ROOT_NAMES:
            return True
        if rel.startswith(K_RUST_ROOT_PREFIXES) or "/src/bin/" in rel or "/tests/" in rel:
            return True
        return False

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Returns the parent directory name as an alias for mod.rs files."""
        posix = PurePosixPath(entry.rel_path)
        if posix.name != "mod.rs":
            return ()
        parent = posix.parent.name
        if not parent or parent in ("src", "."):
            return ()
        return ((entry.rel_path, parent),)

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Returns no extra globs beyond universal glob extraction."""
        return ()

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Returns no opaque directories for Rust repositories."""
        return ()

    def extract_python_privates(
        self, entry: FileEntry, text: str,
    ) -> tuple[PythonPrivateDef, ...]:
        """Returns no Python private definitions for Rust files."""
        return ()
