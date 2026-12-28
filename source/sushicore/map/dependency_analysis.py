# dependency_analysis.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Answers who depends on whom in a dependency map, and where the graph is in trouble."""

from __future__ import annotations

import posixpath
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from typing import final

from .errors import AmbiguousModuleError, UnknownModuleError
from .model import K_CODE_SUFFIXES, Link, Location, Module, ModuleKind, RepositoryMap
from .strong_groups import strong_groups


K_HEADER_SUFFIXES = frozenset({".h", ".hh", ".hpp", ".hxx", ".inl", ".ipp", ".cuh", ".glsl"})


def is_nested(first: str, second: str) -> bool:
    """Returns whether one of two module folders lies inside the other."""
    return first.startswith(f"{second}/") or second.startswith(f"{first}/")


@dataclass(frozen=True, slots=True)
class Relation:
    """Describes how one module depends on another: by includes, by a CMake line, or both."""

    source: str
    target: str
    includes: int
    first_include: Location | None
    link: Link | None


@final
class DependencyAnalysis:
    """Queries the module graph of one `RepositoryMap`."""

    def __init__(self, repository: RepositoryMap) -> None:
        """Folds the file-level includes and the declared links into module-level relations."""
        self.repository = repository
        counts: dict[tuple[str, str], int] = {}
        first: dict[tuple[str, str], Location] = {}
        self._files_between: dict[tuple[str, str], set[str]] = {}
        self._included_by: dict[str, list[str]] = {}
        for include in repository.includes:
            self._included_by.setdefault(include.source, []).append(include.target)
            source = repository.owners.get(include.source)
            target = repository.owners.get(include.target)
            if not source or not target or source == target:
                continue
            key = (source, target)
            counts[key] = counts.get(key, 0) + 1
            first.setdefault(key, Location(include.source, include.line))
            self._files_between.setdefault(key, set()).add(include.source)
        links = {(link.source, link.target): link for link in repository.links}
        named = {key for key, link in links.items() if link.direct}
        self._outside: dict[str, set[str]] = {}
        for path, packages in repository.outside.items():
            owner = repository.owners.get(path)
            if owner:
                self._outside.setdefault(owner, set()).update(packages)
        self._out: dict[str, dict[str, Relation]] = {}
        self._in: dict[str, dict[str, Relation]] = {}
        for key in sorted(counts.keys() | named):
            relation = Relation(*key, counts.get(key, 0), first.get(key), links.get(key))
            self._out.setdefault(key[0], {})[key[1]] = relation
            self._in.setdefault(key[1], {})[key[0]] = relation

    def find(self, query: str) -> Module:
        """Returns the module *query* names, by directory, by name or by target name.

        Raises:
            UnknownModuleError: When no module answers to *query*.
            AmbiguousModuleError: When several do; the message lists their directories.
        """
        modules = self.repository.modules
        direct = modules.get(query.replace("\\", "/").strip("/"))
        if direct is not None:
            return direct
        named = [m for m in modules.values() if query == m.name or query in m.targets]
        preferred = [m for m in named if m.kind is not ModuleKind.TEST] or named
        if len(preferred) == 1:
            return preferred[0]
        if preferred:
            listing = "\n".join(f"  {m.directory}" for m in preferred)
            raise AmbiguousModuleError(f"`{query}` names {len(preferred)} modules; give one directory:\n{listing}")
        close = sorted(m.name for m in modules.values() if query.lower() in m.name.lower())[:8]
        hint = f" Close names: {', '.join(close)}." if close else ""
        raise UnknownModuleError(f"no module is called `{query}`.{hint}")

    def dependencies(self, directory: str) -> list[Relation]:
        """Returns what the module at *directory* depends on, the most included first."""
        return self._ordered(self._out.get(directory, {}).values(), by_source=False)

    def dependents(self, directory: str) -> list[Relation]:
        """Returns who depends on the module at *directory*, the heaviest user first."""
        return self._ordered(self._in.get(directory, {}).values(), by_source=True)

    def path(self, start: str, goal: str) -> list[Relation]:
        """Returns a shortest chain of relations from *start* to *goal*, or an empty list."""
        arrived: dict[str, Relation] = {}
        waiting = deque([start])
        while waiting and goal not in arrived:
            here = waiting.popleft()
            for target, relation in self._out.get(here, {}).items():
                if target != start and target not in arrived:
                    arrived[target] = relation
                    waiting.append(target)
        if goal not in arrived:
            return []
        chain = [arrived[goal]]
        while chain[-1].source != start:
            chain.append(arrived[chain[-1].source])
        return chain[::-1]

    def detachment(self, directories: Iterable[str]) -> list[Relation]:
        """Returns every relation from a module outside *directories* into one inside them."""
        leaving = set(directories)
        found = [
            relation
            for directory in leaving
            for relation in self._in.get(directory, {}).values()
            if relation.source not in leaving
        ]
        return self._ordered(found, by_source=True)

    def ships(self, directory: str) -> bool:
        """Returns whether the module at *directory* is something other than tests."""
        return self.repository.modules[directory].kind is not ModuleKind.TEST

    def shipped(self) -> list[str]:
        """Returns the folder of every module that is something other than tests, sorted."""
        return sorted(directory for directory in self.repository.modules if self.ships(directory))

    def shipped_relations(self) -> list[Relation]:
        """Returns every relation between two modules that are not tests, sorted by its ends."""
        return [
            relation
            for source in self.shipped()
            for target, relation in sorted(self._out.get(source, {}).items())
            if self.ships(target)
        ]

    def files_between(self, relation: Relation) -> frozenset[str]:
        """Returns the files of the relation's source that include something of its target."""
        return frozenset(self._files_between.get((relation.source, relation.target), ()))

    def cycles(self) -> list[tuple[str, ...]]:
        """Returns the groups of non-test modules that include each other, largest first.

        A module and one that lies inside its folder are parts of each other and make no circle.
        Neither does a folder of several targets, where the user and the used may be two of them.
        """
        whole = {
            directory for directory in self.shipped()
            if len(self.repository.modules[directory].targets) <= 1
        }
        graph = {
            source: [
                target for target, relation in targets.items()
                if relation.includes and target in whole and not is_nested(source, target)
            ]
            for source, targets in self._out.items()
            if source in whole
        }
        found = [tuple(sorted(group)) for group in strong_groups(graph) if len(group) > 1]
        return sorted(found, key=lambda group: (-len(group), group))

    def undeclared(self) -> list[Relation]:
        """Returns the non-test relations whose includes no CMake line, direct or public, accounts for.

        A module that links a library with neither code nor a readable link is left out: what such
        a library hands on is known to CMake alone.
        """
        linked: dict[str, set[str]] = {}
        public: dict[str, set[str]] = {}
        for link in self.repository.links:
            linked.setdefault(link.source, set()).add(link.target)
            if link.public:
                public.setdefault(link.source, set()).add(link.target)
        opaque = set(self.repository.modules) - self._owning(K_CODE_SUFFIXES) - linked.keys()
        found: list[Relation] = []
        for source, targets in self._out.items():
            if not self.ships(source):
                continue
            reached = set(linked.get(source, ()))
            waiting = list(reached)
            while waiting:
                for further in public.get(waiting.pop(), ()):
                    if further not in reached:
                        reached.add(further)
                        waiting.append(further)
            if reached & opaque:
                continue
            found.extend(r for t, r in targets.items() if r.includes and t not in reached)
        return self._ordered(found, by_source=True)

    def unused(self) -> list[Relation]:
        """Returns the non-test modules' declared dependencies on headers that no file includes."""
        with_headers = self._owning(K_HEADER_SUFFIXES)
        with_code = self._owning(K_CODE_SUFFIXES)
        found = [
            relation
            for targets in self._out.values()
            for relation in targets.values()
            if relation.link is not None
            and relation.link.direct
            and not relation.includes
            and relation.target in with_headers
            and relation.source in with_code
            and self.ships(relation.source)
            and not self._uses_a_package_of(relation)
            and not (relation.link.headers_only and self._reaches(relation))
        ]
        return self._ordered(found, by_source=True)

    def _owning(self, suffixes: frozenset[str]) -> set[str]:
        """Returns the modules that own at least one file with one of *suffixes*."""
        return {
            owner
            for path, owner in self.repository.owners.items()
            if posixpath.splitext(path)[1] in suffixes
        }

    def _reaches(self, relation: Relation) -> bool:
        """Returns whether a chain of includes leads from a file of the source into the target."""
        owners = self.repository.owners
        waiting = [path for path, owner in owners.items() if owner == relation.source]
        seen = set(waiting)
        while waiting:
            for included in self._included_by.get(waiting.pop(), ()):
                if owners.get(included) == relation.target:
                    return True
                if included not in seen:
                    seen.add(included)
                    waiting.append(included)
        return False

    def _uses_a_package_of(self, relation: Relation) -> bool:
        """Returns whether the source includes from an outside package the target hands on."""
        handed = self.repository.packages.get(relation.target, frozenset())
        return not handed.isdisjoint(self._outside.get(relation.source, ()))

    def _ordered(self, relations: Iterable[Relation], *, by_source: bool) -> list[Relation]:
        """Returns *relations* by include count, then by the name of the far end."""
        return sorted(
            relations,
            key=lambda r: (-r.includes, r.source if by_source else r.target, r.target, r.source),
        )
