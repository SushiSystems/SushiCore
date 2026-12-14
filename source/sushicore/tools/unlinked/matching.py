# matching.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Matches a path against globs, opaque folders and the token index, without disk I/O."""

from __future__ import annotations

import fnmatch
from collections.abc import Mapping, Sequence

from sushicore.tools.unlinked.model import GlobRule


def _match_pattern(candidate: str, pattern: str) -> bool:
    """Reports whether a POSIX relative path matches a glob pattern, including zero-depth **."""
    if fnmatch.fnmatchcase(candidate, pattern):
        return True
    return "**/" in pattern and fnmatch.fnmatchcase(candidate, pattern.replace("**/", ""))


def is_glob_matched(rel_path: str, globs: Sequence[GlobRule]) -> bool:
    """Reports whether any collected build or config glob covers rel_path."""
    for rule in globs:
        if rule.base_dir:
            prefix = rule.base_dir + "/"
            if not rel_path.startswith(prefix):
                continue
            candidate = rel_path[len(prefix):]
        else:
            candidate = rel_path
        if _match_pattern(candidate, rule.pattern):
            return True
    return False


def is_in_opaque_dir(rel_path: str, opaque_dirs: frozenset[str]) -> bool:
    """Reports whether rel_path sits inside a directory marked opaque by dynamic discovery."""
    if "" in opaque_dirs:
        return True
    return any(rel_path.startswith(folder + "/") for folder in opaque_dirs)


def is_referenced_externally(
    self_ids: frozenset[int],
    tokens: Sequence[str],
    seen_in: Mapping[str, int],
) -> bool:
    """Reports whether any alias token appeared in a file outside self_ids."""
    for token in tokens:
        owner = seen_in.get(token)
        if owner is not None and owner not in self_ids:
            return True
    return False
