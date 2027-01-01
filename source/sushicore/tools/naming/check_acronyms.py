# check_acronyms.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks that each declared name spells its acronyms in the one form, such as `BodyID`.

`tools/settings.py` may set `K_ACRONYMS`, `K_ACRONYM_ALLOWED_NAMES` and `K_ACRONYM_SKIPPED_PATHS`.

Usage: python -m sushicore.tools.naming.check_acronyms [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from sushicore.tools import repo_settings as settings
from sushicore.tools.checking.checker import Checker, Issue, run
from sushicore.tools.checking.ignored_paths import drop_ignored, walk_files
from sushicore.tools.checking.source_file import SourceFile, read_files
from sushicore.tools.naming.acronym_table import spellings
from sushicore.tools.naming.declared_names import declared_names, language_of
from sushicore.tools.naming.speller import Speller

#: Folders that hold code another project wrote.
K_FOREIGN_FOLDERS = frozenset({
    "third_party", "ThirdParty", "external", "vendor", "vendored", "node_modules", "Plugins", "dist", "build",
})
K_ALLOWED_NAMES: frozenset[str] = frozenset(getattr(settings, "K_ACRONYM_ALLOWED_NAMES", ()))
K_SKIPPED_PATHS: tuple[str, ...] = tuple(getattr(settings, "K_ACRONYM_SKIPPED_PATHS", ()))
K_SPELLER = Speller(spellings(tuple(getattr(settings, "K_ACRONYMS", ()))))


@dataclass(frozen=True, slots=True)
class NamedSource:
    """Holds one source file and the names allowed to break the rule."""

    source: SourceFile
    allowed: frozenset[str]


def is_own_source(path: Path, root: Path) -> bool:
    """Returns whether a file is source of a known language outside every foreign folder."""
    relative = path.relative_to(root)
    if any(relative.as_posix().startswith(entry.rstrip("/") + "/") for entry in K_SKIPPED_PATHS):
        return False
    return language_of(path) is not None and not K_FOREIGN_FOLDERS.intersection(relative.parts[:-1])


def collect(paths: list[Path]) -> Iterator[NamedSource]:
    """Yields each source file below the paths that git does not ignore."""
    for root in paths:
        files = [root] if root.is_file() else [p for p in walk_files(root) if is_own_source(p, root)]
        kept = drop_ignored(root if root.is_dir() else root.parent, files)
        for source in read_files(kept, lambda path: language_of(path) is not None):
            yield NamedSource(source, K_ALLOWED_NAMES)


def rule_acronym_spelling(subject: NamedSource) -> Iterator[Issue]:
    """Yields an issue for each declared name that spells an acronym as an ordinary word."""
    seen: set[tuple[str, int]] = set()
    for name, line in declared_names(subject.source):
        if name in subject.allowed or (name, line) in seen:
            continue
        seen.add((name, line))
        for word, right in K_SPELLER.wrong_words(name):
            yield Issue(subject.source.path, line, f"`{name}` writes `{word}`; the acronym is `{right}`")


K_CHECKER: Checker[NamedSource] = Checker(
    description="Checks the spelling of acronyms in declared names.",
    collect=collect,
    rules={"acronym_spelling": rule_acronym_spelling},
)


if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
