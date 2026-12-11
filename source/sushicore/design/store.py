# store.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads and writes the design topics of one repository and answers which topic owns a module.

A topic is the folder `docs/design/<TOPIC>/`, whose `README.md` is its document; a topic under
revision sits in `docs/design/_REVISION/<TOPIC>/`.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import final

from ..files import DiskFiles, Files
from .errors import DesignError, OwnedModuleError, TopicNotFoundError
from .model import (
    K_CLOSED_PHASE_STATES,
    K_MODULES_FIELD,
    K_PHASE_STATES,
    Phase,
    TopicDocument,
    is_topic_name,
    next_phase_id,
    open_status,
    parse_topic,
    render_topic,
    replace_field,
    replace_phases,
    replace_status,
    shipped_status,
)

K_DESIGN = Path("docs") / "design"
K_AGENT = Path("docs") / "agent"
K_README = "README.md"
K_REVISION = "_REVISION"
K_INDEXES = frozenset({"README.md", "REMAINING_WORK.md"})
K_WORK_FILES_IN_ORDER = ("SPEC.md", "PLAN.md", "REPORT.md")


@final
@dataclass(frozen=True, slots=True)
class Topic:
    """One topic: its name, its document and the frame read from it."""

    name: str
    path: Path
    document: TopicDocument

    def is_under_revision(self) -> bool:
        """Returns whether the topic waits in _REVISION."""
        return K_REVISION in self.path.parts


@final
class DesignStore:
    """The design topics of one repository."""

    def __init__(
        self,
        root: Path,
        today: Callable[[], datetime.date] = datetime.date.today,
        files: Files | None = None,
    ) -> None:
        """Keeps the repository root, the clock a status line is dated with and the files read."""
        self.root = root
        self.design = root / K_DESIGN
        self.today = today
        self.files: Files = files if files is not None else DiskFiles()

    def documents(self) -> list[Path]:
        """Returns every topic document, a loose one in docs/design and those under revision included."""
        files = self.files
        if not files.is_dir(self.design):
            return []
        revision = self.design / K_REVISION
        listed = files.children(self.design)
        found = [
            path for path in listed
            if path.suffix == ".md" and files.is_file(path) and path.name not in K_INDEXES
        ]
        found += [folder / K_README for folder in listed if files.is_dir(folder) and folder != revision]
        found += [folder / K_README for folder in files.children(revision) if files.is_dir(folder)]
        return found

    def loose_documents(self) -> list[Path]:
        """Returns each document that sits directly in docs/design and is not an index."""
        return [path for path in self.documents() if path.parent == self.design]

    def topic_paths(self) -> dict[str, Path]:
        """Returns the document of each topic by name."""
        return {
            path.parent.name if path.name == K_README else path.stem: path
            for path in self.documents() if self.files.is_file(path)
        }

    def topics(self) -> list[Topic]:
        """Returns every topic with its frame."""
        return [
            Topic(name, path, parse_topic(self.files.read_text(path)))
            for name, path in self.topic_paths().items()
        ]

    def topic(self, name: str) -> Topic:
        """Returns one topic.

        @throws TopicNotFoundError When no topic has the name.
        """
        path = self.topic_paths().get(name)
        if path is None:
            raise TopicNotFoundError(f"'{name}' is not a design topic")
        return Topic(name, path, parse_topic(self.files.read_text(path)))

    def open_documents(self) -> list[Path]:
        """Returns the document of each topic whose status is Open, those under revision left out."""
        return [topic.path for topic in self.topics() if topic.document.is_open() and not topic.is_under_revision()]

    def owners(self) -> dict[str, list[str]]:
        """Returns each module path a topic names, with every topic that names it.

        A topic under revision is frozen until it is rewritten, so it owns nothing.
        """
        found: dict[str, list[str]] = {}
        for topic in self.topics():
            if topic.is_under_revision():
                continue
            for module in topic.document.modules() or []:
                found.setdefault(_normal(module), []).append(topic.name)
        return found

    def owner(self, path: str) -> str | None:
        """Returns the topic that owns the module holding *path*, the deepest named module first."""
        return deepest_owner(self.owners(), path)

    def resolver(self) -> TopicResolver:
        """Returns a resolver that answers which topic a path belongs to, read from the topics once."""
        return TopicResolver(self.owners(), frozenset(self.topic_paths()), self.relative(self.design))

    def claimed(self, modules: list[str]) -> list[tuple[str, str, str]]:
        """Returns each module of *modules* that lies in, holds or is a module a topic names.

        Each item is the asked module, the module named and the topic naming it.
        """
        found: list[tuple[str, str, str]] = []
        for asked in modules:
            mine = PurePosixPath(_normal(asked))
            for module, names in self.owners().items():
                theirs = PurePosixPath(module)
                if mine == theirs or theirs in mine.parents or mine in theirs.parents:
                    found += [(asked, module, name) for name in names]
        return found

    def create(self, name: str, *, modules: list[str], about: str) -> Path:
        """Writes a new topic and returns its document.

        @throws DesignError When the name is not a topic name or is taken, a module does not
            exist, or *about* is empty.
        @throws OwnedModuleError When another topic owns a module, or one inside or around it.
        """
        if not is_topic_name(name):
            raise DesignError(f"'{name}' is not a topic name: upper case words joined by _")
        if name in self.topic_paths():
            raise DesignError(f"the topic {name} exists; add a page or a phase to it")
        if not about.strip():
            raise DesignError("--about says in one sentence what the topic is")
        for module in modules:
            if not self.files.exists(self.root / module):
                raise DesignError(f"the module '{module}' is not in the repository")
        claimed = self.claimed(modules)
        if claimed:
            asked, module, owner = claimed[0]
            raise OwnedModuleError(
                f"'{asked}' is owned by {owner}, which names '{module}'; "
                f"add a page to {owner} with `design page {owner} <PAGE>`"
            )
        path = self.design / name / K_README
        title = name.replace("_", " ").capitalize()
        self.write_file(path, render_topic(title, about.strip(), [_normal(m) for m in modules], []))
        return path

    def add_page(self, name: str, page: str) -> Path:
        """Writes an empty page beside a topic's README.md and returns it.

        @throws DesignError When the topic is a loose file, or the page exists.
        """
        topic = self.topic(name)
        if topic.path.name != K_README:
            raise DesignError(f"{name} is a loose file; give it its folder first")
        stem = page.removesuffix(".md").upper()
        if not is_topic_name(stem):
            raise DesignError(f"'{page}' is not a page name: upper case words joined by _")
        path = topic.path.parent / f"{stem}.md"
        if self.files.exists(path):
            raise DesignError(f"{path} exists")
        self.write_file(path, f"# {stem.replace('_', ' ').capitalize()}\n")
        return path

    def add_phase(self, name: str, text: str) -> Phase:
        """Adds a planned phase at the end of a topic's table and reopens a shipped topic.

        The phase takes the next number of the table.

        @throws DesignError When the text is empty.
        """
        topic = self.topic(name)
        if not text.strip():
            raise DesignError("a phase says what it delivers")
        phase = Phase(next_phase_id(topic.document.phases), " ".join(text.split()), "planned")
        self._write_phases(topic, [*topic.document.phases, phase])
        return phase

    def set_phase_state(self, name: str, number: int, state: str) -> str:
        """Moves the phase of a number to a state and returns the topic's status line after it.

        @throws DesignError When the state is unknown or the topic has no such phase.
        """
        if state not in K_PHASE_STATES:
            raise DesignError(f"a phase state is one of {', '.join(K_PHASE_STATES)}")
        topic = self.topic(name)
        phases = topic.document.phases
        ident = str(number)
        if not any(phase.ident == ident for phase in phases):
            raise DesignError(f"{name} has no phase {ident}")
        changed = [Phase(p.ident, p.text, state) if p.ident == ident else p for p in phases]
        return self._write_phases(topic, changed)

    def set_modules(self, name: str, modules: list[str]) -> None:
        """Rewrites a topic's Modules line."""
        topic = self.topic(name)
        value = ", ".join(f"`{_normal(m)}`" for m in modules) if modules else "none"
        text = self.files.read_text(topic.path)
        self.write_file(topic.path, replace_field(text, K_MODULES_FIELD, value))

    def relative(self, path: Path) -> str:
        """Returns a path from the repository root."""
        return path.relative_to(self.root).as_posix()

    def work_documents(self) -> list[Path]:
        """Returns the first file of each work folder, the one that carries its metadata."""
        agent = self.root / K_AGENT
        found: list[Path] = []
        for folder in self.files.children(agent):
            first = next((folder / n for n in K_WORK_FILES_IN_ORDER if self.files.is_file(folder / n)), None)
            if first is not None:
                found.append(first)
        return found

    def _write_phases(self, topic: Topic, phases: list[Phase]) -> str:
        """Writes a topic's phase table and the status it implies; returns the status."""
        text = replace_phases(self.files.read_text(topic.path), phases)
        is_closed = bool(phases) and all(phase.state in K_CLOSED_PHASE_STATES for phase in phases)
        status = topic.document.status.removeprefix("**Status:** ")
        if is_closed:
            status = shipped_status(self.today())
        elif not topic.document.is_open():
            status = open_status(phases)
        self.write_file(topic.path, replace_status(text, status))
        return status

    def write_file(self, path: Path, text: str) -> None:
        """Writes a design file with LF line ends."""
        self.files.write_text(path, text)


@final
class TopicResolver:
    """Answers which topic a path belongs to, from the topics as they were read once."""

    def __init__(self, owners: dict[str, list[str]], names: frozenset[str], design: str) -> None:
        """Keeps the owner of each module, the topic names and the design folder from the root."""
        self._owners = owners
        self._names = names
        self._design = PurePosixPath(design)

    def topic_of(self, path: str) -> str | None:
        """Returns the topic a path belongs to, or None.

        A path under docs/design belongs to the topic whose folder or loose file holds it; any
        other path belongs to the topic that owns its module.
        """
        target = PurePosixPath(_normal(path))
        if self._design not in target.parents:
            return deepest_owner(self._owners, path)
        parts = [part for part in target.relative_to(self._design).parts if part != K_REVISION]
        name = parts[0].removesuffix(".md") if parts else ""
        return name if name in self._names else None


def deepest_owner(owners: dict[str, list[str]], path: str) -> str | None:
    """Returns the topic naming the deepest module of *owners* that holds *path*, or None."""
    target = PurePosixPath(_normal(path))
    best: tuple[int, str] | None = None
    for module, names in owners.items():
        candidate = PurePosixPath(module)
        if target == candidate or candidate in target.parents:
            depth = len(candidate.parts)
            if best is None or depth > best[0]:
                best = (depth, names[0])
    return None if best is None else best[1]


def _normal(path: str) -> str:
    """Returns a module path from the root with forward slashes and no trailing slash."""
    return path.strip().strip("`").replace("\\", "/").rstrip("/").removeprefix("./")
