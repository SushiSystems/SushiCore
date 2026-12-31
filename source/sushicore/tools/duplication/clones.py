# clones.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds runs of the same code lines in two places, over the text of files in memory."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from sushicore.tools.checking.source_file import SourceFile

#: How many tokens two places must share before they are reported.
K_CLONE_TOKENS = 100
#: How many lines in a row are looked up at once.
K_WINDOW = 3
K_TOKEN = re.compile(r"[A-Za-z_]\w*|\d[\w.]*|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|[^\w\s]")
#: A line that says nothing about how the code works: a comment, a directive or an import.
K_SKIPPED_LINE = re.compile(r"(?://|#|/?\*|\"{3}|'{3}|import\b|from\b.*\bimport\b|using\b|use\b|export \{)")
K_WORD = re.compile(r"\w")


@dataclass(frozen=True, slots=True)
class CodeLine:
    """Holds one line of code: its number and its text with every space run made one."""

    number: int
    text: str


@dataclass(frozen=True, slots=True)
class Clone:
    """Holds one run of lines that two places share: where each starts and ends, and its tokens."""

    path: Path
    first: int
    last: int
    other: Path
    other_first: int
    other_last: int
    tokens: int


def code_lines(text: str) -> list[CodeLine]:
    """Returns the lines of code of a text; a blank line, a comment, an import and a lone brace are left out."""
    return [CodeLine(number, " ".join(line.split())) for number, line in enumerate(text.splitlines(), start=1)
            if K_WORD.search(line) and not K_SKIPPED_LINE.match(line.lstrip())]


def clones_of(changed: Mapping[Path, frozenset[int]], sources: Iterable[SourceFile],
              floor: int = K_CLONE_TOKENS) -> list[Clone]:
    """Returns the runs of at least *floor* tokens that a changed line shares with another place.

    *changed* names the changed lines of each file, and *sources* holds those files and the ones they
    are compared with. A pair of places is returned once.
    """
    files = {source.path: code_lines(source.text) for source in sources}
    index: dict[tuple[str, ...], list[tuple[Path, int]]] = defaultdict(list)
    for path in changed:
        lines = files.get(path, [])
        for start in range(len(lines) - K_WINDOW + 1):
            window = lines[start:start + K_WINDOW]
            if any(line.number in changed[path] for line in window):
                index[tuple(line.text for line in window)].append((path, start))
    known = {text for window in index for text in window}
    clones: dict[tuple[Path, int, Path, int], Clone] = {}
    for other, lines in files.items():
        for start in range(len(lines) - K_WINDOW + 1):
            if lines[start].text not in known:
                continue
            for path, at in index.get(tuple(line.text for line in lines[start:start + K_WINDOW]), ()):
                if (path, at) != (other, start):
                    _grow(clones, (path, files[path], at), (other, lines, start))
    return sorted((clone for clone in clones.values() if clone.tokens >= floor),
                  key=lambda clone: (-clone.tokens, str(clone.path), clone.first))


def _grow(clones: dict[tuple[Path, int, Path, int], Clone], one: tuple[Path, list[CodeLine], int],
          two: tuple[Path, list[CodeLine], int]) -> None:
    """Adds the longest run through two equal lines, under the places it starts at, unless it is there."""
    (path, lines, at), (other, other_lines, start) = one, two
    while at > 0 and start > 0 and lines[at - 1].text == other_lines[start - 1].text:
        at, start = at - 1, start - 1
    if (path, at, other, start) in clones or (other, start, path, at) in clones:
        return
    length = 0
    reach = min(len(lines) - at, len(other_lines) - start)
    if path == other:
        reach = min(reach, abs(at - start))
    while length < reach and lines[at + length].text == other_lines[start + length].text:
        length += 1
    if length == 0:
        return
    tokens = sum(len(K_TOKEN.findall(line.text)) for line in lines[at:at + length])
    clones[(path, at, other, start)] = Clone(
        path, lines[at].number, lines[at + length - 1].number,
        other, other_lines[start].number, other_lines[start + length - 1].number, tokens)
