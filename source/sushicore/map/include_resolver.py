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
#: An include with what decides whether it is always read: the conditions opened and closed before it.
K_DIRECTIVE = re.compile(
    r'^[ \t]*#[ \t]*(?:(?P<open>if(?:n?def)?)\b|(?P<close>endif)\b'
    r'|include[ \t]*(?P<mark>[<"])(?P<spelled>[^>"\n]+)[>"])',
    re.MULTILINE,
)
#: The include guard of a header: a condition on a name the next line defines.
K_GUARD = re.compile(
    r"^[ \t]*#[ \t]*ifndef[ \t]+(\w+)[^\n]*\n\s*#[ \t]*define[ \t]+\1\b", re.MULTILINE
)
#: What may stand above the first code of a file: space, comments and directives.
K_PREAMBLE = re.compile(r"(?:\s+|//[^\n]*|/\*.*?\*/|#(?:[^\n\\]|\\.)*)*", re.DOTALL)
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
        guard = K_GUARD.search(text)
        code = K_PREAMBLE.match(text).end()
        line, scanned, conditions, opened = 1, 0, 0, 0
        for match in K_DIRECTIVE.finditer(text):
            line += text.count("\n", scanned, match.start())
            scanned = match.start()
            if match["open"]:
                is_guard = opened == 0 and guard is not None and guard.start() == match.start()
                opened += 1
                conditions += 0 if is_guard else 1
                continue
            if match["close"]:
                conditions = max(0, conditions - 1)
                continue
            spelled = match["spelled"].replace("\\", "/")
            target = self.resolve(source, spelled)
            if target is not None and target != source:
                certain = (
                    conditions == 0
                    and text.rfind("/*", 0, scanned) <= text.rfind("*/", 0, scanned)
                    and self._is_only_answer(source, spelled, match["mark"] == '"')
                )
                found.append(Include(source, target, line, certain, late=scanned > code))
        return found

    def _is_only_answer(self, source: str, spelled: str, quoted: bool) -> bool:
        """Returns whether a compiler can find no other file for *spelled* in the repository.

        A quoted include is answered beside its file first. Any other needs a folder in its name,
        since a bare name may be a header of the system, and one file that carries it.
        """
        beside = posixpath.normpath(posixpath.join(posixpath.dirname(source), spelled))
        if quoted and beside in self._paths:
            return True
        named = [
            path for path in self._by_name.get(posixpath.basename(spelled), [])
            if path == spelled or path.endswith("/" + spelled)
        ]
        return "/" in spelled and len(named) == 1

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
