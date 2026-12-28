# link_resolver.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Resolves the names CMake files link by to the module folders they stand for."""

from __future__ import annotations

import posixpath
from collections.abc import Collection, Iterator, Sequence
from typing import final

from .cmake_targets import CMakeDeclarations, DeclaredLink
from .model import Link, ModuleKind


@final
class LinkResolver:
    """Turns the declared links of one repository into dependencies between its modules.

    A link to a module's target is direct. A link to the internal target of a module, or to an
    interface target that hands on other modules' include folders, also brings modules along.
    """

    def __init__(self, declarations: Sequence[CMakeDeclarations], modules: Collection[str]) -> None:
        """Indexes what *declarations* declare; *modules* are the folders that count as modules."""
        self._modules = frozenset(modules)
        self._by_target: dict[str, str] = {}
        self._by_short: dict[str, str] = {}
        self._aliases: dict[str, str] = {}
        self._internals: dict[str, str] = {}
        interfaces: set[str] = set()
        for declaration in declarations:
            self._aliases.update(declaration.aliases)
            self._internals.update(declaration.internals)
            for target in declaration.targets:
                directory = posixpath.dirname(target.where.path)
                if target.interface:
                    interfaces.add(target.name)
                if target.kind is ModuleKind.TEST:
                    self._by_target.setdefault(target.name, directory)
                else:
                    self._by_target[target.name] = directory
                    self._by_short.setdefault(target.short_name, directory)
                    self._by_short.setdefault("/".join(directory.split("/")[-2:]), directory)
        self._declared = [
            (link, {t.name: posixpath.dirname(t.where.path) for t in declaration.targets})
            for declaration in declarations
            for link in declaration.links
        ]
        self._by_owner: dict[str, list[str]] = {}
        for link, _ in self._declared:
            owner = self._key_of(link.owner)
            if owner is not None:
                self._by_owner.setdefault(owner, []).append(link.wanted)
        self._bundles: dict[str, set[str]] = {}
        for declaration in declarations:
            for root in declaration.include_roots:
                owner = self._key_of(root.owner)
                handed = self._module_above(root.directory)
                if owner in interfaces and handed and handed != self._directory_of(owner):
                    self._bundles.setdefault(owner, set()).add(handed)

    def links(self) -> tuple[Link, ...]:
        """Returns one link per pair of modules; a direct one wins, then a full one, then a public one."""
        found: dict[tuple[str, str], Link] = {}
        for declared, own in self._declared:
            if self._key_of(declared.owner) in self._bundles:
                continue
            source = self._source_of(declared, own)
            if not source:
                continue
            for target, direct in self._targets_of(declared.wanted):
                if source == target:
                    continue
                link = Link(source, target, declared.public, declared.where, direct, declared.headers_only)
                kept = found.get((source, target))
                if kept is None or self._strength(link) > self._strength(kept):
                    found[source, target] = link
        return tuple(found.values())

    def _strength(self, link: Link) -> tuple[bool, bool, bool]:
        """Returns what decides which of two links between the same modules is kept."""
        return link.direct, not link.headers_only, link.public

    def delivered(self) -> frozenset[str]:
        """Returns the module folders the root CMakeLists.txt links into a target of its own."""
        return frozenset(
            directory
            for declared, own in self._declared
            if self._source_of(declared, own) == ""
            for directory, _ in self._targets_of(declared.wanted)
        )

    def opened(self) -> frozenset[tuple[str, str]]:
        """Returns each pair of a module folder and one whose internal target it links by name."""
        found: set[tuple[str, str]] = set()
        for declared, own in self._declared:
            module = self._internals.get(declared.wanted)
            source = self._source_of(declared, own)
            target = self._directory_of(module) if module else None
            if source and target:
                found.add((source, target))
        return frozenset(found)

    def packages(self) -> dict[str, frozenset[str]]:
        """Returns, per module folder, the namespaces of the outside targets it links publicly."""
        found: dict[str, set[str]] = {}
        for declared, own in self._declared:
            outside = "::" in declared.wanted and self._key_of(declared.wanted) is None
            if not declared.public or not outside:
                continue
            source = self._source_of(declared, own)
            if source:
                found.setdefault(source, set()).add(declared.wanted.split("::", 1)[0])
        return {directory: frozenset(names) for directory, names in found.items()}

    def _key_of(self, wanted: str) -> str | None:
        """Returns the declared name *wanted* stands for, or None for a name from outside."""
        name = self._aliases.get(wanted, wanted)
        for key in (name, name.rsplit("::", 1)[-1]):
            if key in self._by_target or key in self._by_short:
                return key
        return None

    def _directory_of(self, wanted: str) -> str | None:
        """Returns the folder of the target *wanted* names, or None for a name from outside."""
        key = self._key_of(wanted)
        return None if key is None else self._by_target.get(key, self._by_short.get(key))

    def _module_above(self, directory: str) -> str:
        """Returns the nearest module folder at or above *directory*, or an empty string."""
        while directory and directory not in self._modules:
            directory = posixpath.dirname(directory)
        return directory

    def _source_of(self, declared: DeclaredLink, own: dict[str, str]) -> str | None:
        """Returns the folder a link belongs to; a target no line declares belongs to its file's."""
        if declared.owner in own:
            return own[declared.owner]
        if self._key_of(declared.owner) is not None:
            return self._directory_of(declared.owner)
        folder = posixpath.dirname(declared.where.path)
        return folder if folder in self._modules else None

    def _targets_of(
        self, wanted: str, seen: frozenset[str] = frozenset()
    ) -> Iterator[tuple[str, bool]]:
        """Yields the module folders a link to *wanted* reaches, each with whether it is direct."""
        opened = self._internals.get(wanted)
        if opened is not None:
            module = self._key_of(opened)
            if module is None or wanted in seen:
                return
            for directory, _ in self._targets_of(opened, seen | {wanted}):
                yield directory, False
            yield from self._brought_by(module, seen | {wanted})
            return
        key = self._key_of(wanted)
        if key is None or key in seen:
            return
        directory = self._directory_of(wanted)
        if key in self._bundles:
            for handed in (*sorted(self._bundles[key]), directory):
                if handed:
                    yield handed, False
            yield from self._brought_by(key, seen | {key})
        elif directory == "":
            for member in self._by_owner.get(key, ()):
                yield from self._targets_of(member, seen | {key})
        elif directory:
            yield directory, True

    def _brought_by(self, key: str, seen: frozenset[str]) -> Iterator[tuple[str, bool]]:
        """Yields what the links of the target *key* reach, as received and never direct."""
        for member in self._by_owner.get(key, ()):
            for directory, _ in self._targets_of(member, seen):
                yield directory, False
