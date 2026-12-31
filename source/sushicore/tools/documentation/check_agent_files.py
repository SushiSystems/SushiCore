# check_agent_files.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks the size and the traps of the AGENTS.md and CLAUDE.md files, which an agent reads in every session.

Usage: python -m sushicore.tools.documentation.check_agent_files [repository root] [--report] [--rule NAME]

A repository is held to the rules once its AGENTS.md has a `Packs:` line; without one it gets a note.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.checking.ignored_paths import owned_files  # noqa: E402
from sushicore.tools.checking.source_file import line_of  # noqa: E402
from sushicore.tools.commits.history import git  # noqa: E402
from sushicore.tools.documentation.check_docs_truth import repository_path  # noqa: E402
from sushicore.vendored_paths import is_vendored_path  # noqa: E402

K_AGENTS = "AGENTS.md"
K_CLAUDE = "CLAUDE.md"
K_CROWDED = 0.8
K_SKILL_ROWS = 3
K_BLOCK_LINES = 5
K_TRAPS = "Traps"
K_REASON_FIELDS = ("failed", "cause", "outcome")
#: The fence languages of commands, whose block has no limit.
K_COMMAND_LANGUAGES = frozenset({"", "sh", "bash", "shell", "console", "powershell", "bat"})
K_PACKS = re.compile(r"^Packs: \S", re.MULTILINE)
K_STANDARD = re.compile(r"^Standard: \S", re.MULTILINE)
K_HEADING = re.compile(r"^## (?P<title>.+?)\s*$", re.MULTILINE)
K_BULLET = re.compile(r"^- ", re.MULTILINE)
K_COMMENT = re.compile(r"<!--(?P<text>.*?)-->", re.DOTALL)
K_SPAN = re.compile(r"`([^`\n]+)`")
K_FENCE = re.compile(r"^```(?P<language>[\w+-]*)[^\n]*\n(?P<code>.*?)^```", re.MULTILINE | re.DOTALL)
K_TABLE = re.compile(r"(?:^\|.*\n?)+", re.MULTILINE)
K_SKILL_CELL = re.compile(r"^`[a-z][a-z0-9-]*`(?:, `[a-z][a-z0-9-]*`)*$")
K_SKILL_HEADER = re.compile(r"\b(?:skills?|load)\b", re.IGNORECASE)
K_BLAME_TIME = re.compile(r"^author-time (\d+)$", re.MULTILINE)


@dataclass(frozen=True, slots=True)
class Limit:
    """Holds how long one kind of agent file may be."""

    lines: int
    characters: int


K_ROOT_LIMIT = Limit(80, 3500)
K_MODULE_LIMIT = Limit(40, 1800)
K_CLAUDE_LIMIT = Limit(20, 900)


@dataclass(frozen=True, slots=True)
class Trap:
    """Holds one entry of the traps section: its line, its text and the comment that carries its reason."""

    line: int
    text: str
    reason: str


@dataclass(frozen=True, slots=True)
class AgentFile:
    """Holds one agent file: its limit, its text, the names it cites that do not exist and the age of each line.

    `ages` is empty unless the file is crowded.
    """

    path: Path
    text: str
    limit: Limit
    absent: frozenset[str] = frozenset()
    ages: tuple[int, ...] = ()

    @property
    def lines(self) -> int:
        """Returns how many lines the file has."""
        return len(self.text.splitlines())

    @property
    def is_crowded(self) -> bool:
        """Returns whether the file is above the share of its limit at which an old trap makes room for a new one."""
        return self.lines > K_CROWDED * self.limit.lines or len(self.text) > K_CROWDED * self.limit.characters


@dataclass(frozen=True, slots=True)
class AgentFiles:
    """Holds the agent files of one repository, and whether it is held to the rules."""

    root: Path
    files: tuple[AgentFile, ...]
    is_governed: bool


def traps_of(text: str) -> list[Trap]:
    """Returns the bullets below the traps heading of an agent file."""
    headings = list(K_HEADING.finditer(text))
    found: list[Trap] = []
    for index, heading in enumerate(headings):
        if heading["title"] != K_TRAPS:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        bullets = [match.start() for match in K_BULLET.finditer(text, heading.end(), end)]
        for start, stop in zip(bullets, [*bullets[1:], end]):
            body = text[start:stop]
            reason = " ".join(match["text"].strip() for match in K_COMMENT.finditer(body))
            found.append(Trap(line_of(text, start), K_COMMENT.sub("", body).strip(), reason))
    return found


def cited_paths(text: str, top_level: Iterable[str]) -> dict[str, str]:
    """Returns each repository path the traps of an agent file cite, by the token that cites it."""
    entries = frozenset(top_level)
    tokens = [span for trap in traps_of(text) for span in K_SPAN.findall(trap.text)]
    found = {token: repository_path(token, entries) for token in tokens}
    return {token: path for token, path in found.items() if path is not None}


def rule_size(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for each agent file with more lines or characters than its limit."""
    for file in found.files if found.is_governed else ():
        if file.lines > file.limit.lines:
            yield Issue(file.path, file.limit.lines + 1, f"{file.lines} lines, the limit is {file.limit.lines}")
        if len(file.text) > file.limit.characters:
            yield Issue(file.path, 1, f"{len(file.text)} characters, the limit is {file.limit.characters}")


def rule_trap_place(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for each trap that names no path or symbol, and for each path of one that does not exist."""
    for file in found.files if found.is_governed else ():
        for trap in traps_of(file.text):
            spans = K_SPAN.findall(trap.text)
            if not spans:
                yield Issue(file.path, trap.line, "the trap names no path or symbol in backticks")
            for span in spans:
                if span in file.absent:
                    yield Issue(file.path, trap.line, f"the trap names a path that does not exist: {span}")


def rule_trap_reason(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for each trap whose reason lacks one of its three fields."""
    for file in found.files if found.is_governed else ():
        for trap in traps_of(file.text):
            absent = [name for name in K_REASON_FIELDS if not re.search(rf"\b{name}: *[^;\s]", trap.reason)]
            if absent:
                yield Issue(file.path, trap.line, f"the reason of the trap lacks {', '.join(absent)}; write "
                            "<!-- failed: ...; cause: ...; outcome: ... -->")


def rule_skill_map(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for each table that maps tasks to skills, which the doctrine skill holds."""
    for file in found.files if found.is_governed else ():
        for table in K_TABLE.finditer(file.text):
            rows = [row.strip().strip("|").rsplit("|", 1)[-1].strip() for row in table.group().splitlines()]
            named = sum(bool(K_SKILL_CELL.match(cell)) for cell in rows[2:])
            if K_SKILL_HEADER.search(rows[0]) and named > K_SKILL_ROWS:
                yield Issue(file.path, line_of(file.text, table.start()),
                            f"a table of {named} rows names skills; the `Packs:` line and the skill map hold them")


def rule_code_block(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for each code block over the limit that holds something other than commands."""
    for file in found.files if found.is_governed else ():
        for fence in K_FENCE.finditer(file.text):
            count = len(fence["code"].splitlines())
            if fence["language"].lower() not in K_COMMAND_LANGUAGES and count > K_BLOCK_LINES:
                yield Issue(file.path, line_of(file.text, fence.start()),
                            f"a code block of {count} lines, the limit is {K_BLOCK_LINES}; name the file that holds it")


def rule_claude_repeats(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for each section of the root CLAUDE.md that the root AGENTS.md has too."""
    texts = {file.path: file.text for file in found.files}
    titles = set(K_HEADING.findall(texts.get(found.root / K_AGENTS, "")))
    claude = found.root / K_CLAUDE
    for heading in K_HEADING.finditer(texts.get(claude, "")) if found.is_governed else ():
        if heading["title"] in titles:
            yield Issue(claude, line_of(texts[claude], heading.start()),
                        f"repeats the section `{heading['title']}` of {K_AGENTS}, which it imports")


def advice_former_shape(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for a repository whose AGENTS.md has no `Packs:` line, since its rules are not checked."""
    if found.files and not found.is_governed:
        yield Issue(found.root / K_AGENTS, 1, "has no `Packs:` line, so its size and traps are not checked")


def advice_crowded(found: AgentFiles) -> Iterator[Issue]:
    """Yields an issue for each trap of a crowded file, the oldest first by the last change of its line."""
    for file in found.files if found.is_governed else ():
        if not file.is_crowded:
            continue
        traps = [trap for trap in traps_of(file.text) if trap.line <= len(file.ages)]
        for rank, trap in enumerate(sorted(traps, key=lambda trap: file.ages[trap.line - 1]), start=1):
            yield Issue(file.path, trap.line,
                        f"the file is above {K_CROWDED:.0%} of its limit, and this trap is number {rank} of "
                        f"{len(traps)} by age; a new trap replaces an old one")


def _limit(name: str, text: str) -> Limit:
    """Returns the limit of an agent file: the root's for one that declares the standard, else a module's."""
    if Path(name).name == K_CLAUDE:
        return K_CLAUDE_LIMIT
    return K_ROOT_LIMIT if name == K_AGENTS or K_STANDARD.search(text) else K_MODULE_LIMIT


def _ages(root: Path, name: str) -> tuple[int, ...]:
    """Returns when each line of a file last changed, in seconds since 1970, or nothing for a file git has no line of."""
    blame = git(root, "blame", "--line-porcelain", "--", name)
    return tuple(int(time) for time in K_BLAME_TIME.findall(blame or ""))


def _read(root: Path, name: str, top_level: Iterable[str]) -> AgentFile:
    """Reads one agent file, looks up the paths its traps cite and, when it is crowded, the age of its lines."""
    path = root / name
    text = path.read_text(encoding="utf-8", errors="replace")
    absent = frozenset(token for token, cited in cited_paths(text, top_level).items()
                       if not (root / cited).exists() and not (path.parent / cited).exists())
    file = AgentFile(path, text, _limit(name, text), absent)
    return AgentFile(path, text, file.limit, absent, _ages(root, name)) if file.is_crowded else file


def collect(paths: list[Path]) -> Iterable[AgentFiles]:
    """Returns the agent files of each repository: its root CLAUDE.md and each AGENTS.md that is its own."""
    repositories: list[AgentFiles] = []
    for root in (path for path in paths if path.is_dir()):
        names = [name for name in (path.relative_to(root).as_posix() for path in owned_files(root))
                 if name == K_CLAUDE or (Path(name).name == K_AGENTS and not is_vendored_path(name))]
        top_level = [entry.name for entry in root.iterdir()]
        files = tuple(_read(root, name, top_level) for name in names)
        governed = any(file.path == root / K_AGENTS and K_PACKS.search(file.text) for file in files)
        repositories.append(AgentFiles(root, files, governed))
    return repositories


K_CHECKER = Checker(
    description="Checks the size and the traps of the AGENTS.md and CLAUDE.md files.",
    collect=collect,
    rules={
        "rule_size": rule_size,
        "rule_trap_place": rule_trap_place,
        "rule_trap_reason": rule_trap_reason,
        "rule_skill_map": rule_skill_map,
        "rule_code_block": rule_code_block,
        "rule_claude_repeats": rule_claude_repeats,
    },
    advice={"advice_former_shape": advice_former_shape, "advice_crowded": advice_crowded},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
