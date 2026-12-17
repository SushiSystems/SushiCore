# include_resolver.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Resolves the `#include` lines of a source file to files of the same repository."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterable
from typing import final

from .model import Include


K_INCLUDE = re.compile(r'^[ \t]*#[ \t]*include[ \t]*[<"]([^>"\n]+)[>"]', re.MULTILINE)
K_RAW_STRING = re.compile(
    r'(?<!\w)(?:u8|[uUL])?R"(?P<fence>[^()\\\s"]{0,16})\(.*?\)(?P=fence)"', re.DOTALL
)


@final
class IncludeResolver:
    """Finds which file of a repository each spelled include names, without compiler flags."""

    def __init__(self, paths: Iterable[str]) -> None:
        """Indexes *paths*, the repository-relative paths an include may resolve to."""
        self._paths = frozenset(paths)
        self._by_name: dict[str, list[str]] = {}
        for path in sorted(self._paths):
            self._by_name.setdefault(posixpath.basename(path), []).append(path)

    def resolve(self, source: str, spelled: str) -> str | None:
        """Returns the file *spelled* names when written in *source*, or None when it is unclear."""
        beside = posixpath.normpath(posixpath.join(posixpath.dirname(source), spelled))
        if beside in self._paths:
            return beside
        named = [
            path
            for path in self._by_name.get(posixpath.basename(spelled), [])
            if path == spelled or path.endswith("/" + spelled)
        ]
        if len(named) <= 1:
            return named[0] if named else None
        published = [path for path in named if path.endswith("/include/" + spelled)]
        candidates = published or named
        shared = [len(posixpath.commonpath([source, path]) if path else "") for path in candidates]
        best = max(shared)
        nearest = [path for path, length in zip(candidates, shared) if length == best]
        return nearest[0] if len(nearest) == 1 else None

    def includes_of(self, source: str, text: str) -> list[Include]:
        """Returns every include in *text*, the content of *source*, that resolves to another file."""
        found: list[Include] = []
        text = self._without_raw_strings(text)
        line = 1
        scanned = 0
        for match in K_INCLUDE.finditer(text):
            line += text.count("\n", scanned, match.start())
            scanned = match.start()
            target = self.resolve(source, match.group(1).replace("\\", "/"))
            if target is not None and target != source:
                found.append(Include(source, target, line))
        return found

    def packages_of(self, source: str, text: str) -> frozenset[str]:
        """Returns the first folder of each include in *text* that no file of the repository answers."""
        spelled = (
            match.group(1).replace("\\", "/")
            for match in K_INCLUDE.finditer(self._without_raw_strings(text))
        )
        return frozenset(
            path.split("/", 1)[0]
            for path in spelled
            if "/" in path and self.resolve(source, path) is None
        )

    def _without_raw_strings(self, text: str) -> str:
        """Returns *text* with every raw string literal blanked and its line breaks kept."""
        return K_RAW_STRING.sub(lambda match: "\n" * match.group().count("\n"), text)
