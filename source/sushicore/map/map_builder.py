# map_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds the dependency map of a repository from its CMake files and its sources."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterable
from typing import final

from .cmake_targets import CMakeDeclarations, CMakeTargetReader, DeclaredTarget
from .include_resolver import IncludeResolver
from .model import Include, Link, Module, ModuleKind, RepositoryMap
from .repository_files import RepositoryFiles


K_CODE_SUFFIXES = frozenset(
    {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inl", ".ipp", ".cu", ".cuh",
     ".m", ".mm", ".glsl", ".comp", ".vert", ".frag"}
)
K_SHOWN_SUFFIXES = K_CODE_SUFFIXES | {".md", ".cmake", ".py", ".toml"}
K_CMAKE_NAME = "CMakeLists.txt"
K_BRIEF = re.compile(r"@brief[ \t]+(.+?)[ \t]*(?:\*/|$)", re.MULTILINE)
K_DOCSTRING = re.compile(r'^(?:#[^\n]*\n|\s)*"""(.+?)(?:"""|\n)')
K_HEAD_LENGTH = 6000
K_DOCUMENT_LIMIT = 400_000


@final
class MapBuilder:
    """Turns the files of one repository into a `RepositoryMap`."""

    def __init__(self, files: RepositoryFiles, name: str) -> None:
        """Keeps the files to read and *name*, what the repository is called in the output."""
        self._files = files
        self._name = name
        self._reader = CMakeTargetReader()

    def build(self) -> RepositoryMap:
        """Reads the repository and returns its modules, files and dependency edges."""
        paths = [path for path in self._files.paths() if self._is_shown(path)]
        declarations = [
            self._reader.read(path, self._files.read(path))
            for path in paths
            if posixpath.basename(path) == K_CMAKE_NAME
        ]
        modules = self._modules(declarations)
        resolver = IncludeResolver(p for p in paths if posixpath.splitext(p)[1] in K_CODE_SUFFIXES)
        includes: list[Include] = []
        briefs: dict[str, str] = {}
        documents: dict[str, str] = {}
        for path in paths:
            suffix = posixpath.splitext(path)[1]
            if suffix == ".md":
                documents[path] = self._files.read(path)[:K_DOCUMENT_LIMIT]
            elif suffix in K_CODE_SUFFIXES or suffix == ".py":
                text = self._files.read(path)
                pattern = K_DOCSTRING if suffix == ".py" else K_BRIEF
                brief = pattern.search(text[:K_HEAD_LENGTH])
                if brief:
                    briefs[path] = brief.group(1).strip()
                if suffix != ".py":
                    includes.extend(resolver.includes_of(path, text))
        return RepositoryMap(
            name=self._name,
            files=tuple(paths),
            modules=modules,
            owners=self._owners(paths, modules),
            links=self._links(declarations),
            includes=tuple(includes),
            briefs=briefs,
            documents=documents,
        )

    def _is_shown(self, path: str) -> bool:
        """Returns whether *path* belongs on the map: code, build files and documents."""
        return (
            posixpath.basename(path) == K_CMAKE_NAME
            or posixpath.splitext(path)[1] in K_SHOWN_SUFFIXES
        )

    def _modules(self, declarations: Iterable[CMakeDeclarations]) -> dict[str, Module]:
        """Returns one module per directory that declares a target; the root directory owns none."""
        grouped: dict[str, list[DeclaredTarget]] = {}
        for declaration in declarations:
            for target in declaration.targets:
                directory = posixpath.dirname(target.where.path)
                if directory:
                    grouped.setdefault(directory, []).append(target)
        modules: dict[str, Module] = {}
        for directory, targets in grouped.items():
            kinds = {target.kind for target in targets}
            kind = next(
                candidate
                for candidate in (ModuleKind.LIBRARY, ModuleKind.PROGRAM, ModuleKind.TEST)
                if candidate in kinds
            )
            first = next(target for target in targets if target.kind is kind)
            modules[directory] = Module(
                directory=directory,
                name=f"{first.short_name} tests" if kind is ModuleKind.TEST else first.short_name,
                kind=kind,
                targets=tuple(dict.fromkeys(target.name for target in targets)),
                declared_at=first.where,
            )
        return modules

    def _links(self, declarations: list[CMakeDeclarations]) -> tuple[Link, ...]:
        """Returns the declared dependencies whose two ends are modules of this repository."""
        by_target: dict[str, str] = {}
        by_short: dict[str, str] = {}
        aliases: dict[str, str] = {}
        for declaration in declarations:
            aliases.update(declaration.aliases)
            for target in declaration.targets:
                directory = posixpath.dirname(target.where.path)
                if target.kind is ModuleKind.TEST:
                    by_target.setdefault(target.name, directory)
                else:
                    by_target[target.name] = directory
                    by_short.setdefault(target.short_name, directory)
                    by_short.setdefault("/".join(directory.split("/")[-2:]), directory)

        def key_of(wanted: str) -> str | None:
            """Returns the declared name *wanted* stands for, or None for a name from outside."""
            name = aliases.get(wanted, wanted)
            for key in (name, name.rsplit("::", 1)[-1]):
                if key in by_target or key in by_short:
                    return key
            return None

        def directory_of(wanted: str) -> str | None:
            """Returns the directory of the target *wanted* names, or None for an outside name."""
            key = key_of(wanted)
            return None if key is None else by_target.get(key, by_short.get(key))

        umbrellas: dict[str, list[str]] = {}
        for declaration in declarations:
            for declared in declaration.links:
                owner = key_of(declared.owner)
                if owner is not None and directory_of(owner) == "":
                    umbrellas.setdefault(owner, []).append(declared.wanted)

        def directories_of(wanted: str, seen: frozenset[str] = frozenset()) -> Iterable[str]:
            """Yields the module directories *wanted* links, opening up targets of the root file."""
            key = key_of(wanted)
            if key in umbrellas and key not in seen:
                for member in umbrellas[key]:
                    yield from directories_of(member, seen | {key})
            elif key is not None and (found := directory_of(wanted)):
                yield found

        links: dict[tuple[str, str], Link] = {}
        for declaration in declarations:
            own = {target.name: posixpath.dirname(target.where.path) for target in declaration.targets}
            for declared in declaration.links:
                source = own.get(declared.owner, directory_of(declared.owner))
                if not source:
                    continue
                for target_directory in directories_of(declared.wanted):
                    if source == target_directory:
                        continue
                    key = (source, target_directory)
                    if key not in links or (declared.public and not links[key].public):
                        links[key] = Link(source, target_directory, declared.public, declared.where)
        return tuple(links.values())

    def _owners(self, paths: Iterable[str], modules: dict[str, Module]) -> dict[str, str]:
        """Returns, for each file inside a module, the nearest directory above it that is one."""
        owners: dict[str, str] = {}
        for path in paths:
            directory = posixpath.dirname(path)
            while directory and directory not in modules:
                directory = posixpath.dirname(directory)
            if directory:
                owners[path] = directory
        return owners
