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
from .link_resolver import LinkResolver
from .model import K_CODE_SUFFIXES, Include, Module, ModuleKind, RepositoryMap
from .repository_files import RepositoryFiles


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
        outside: dict[str, frozenset[str]] = {}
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
                    packages = resolver.packages_of(path, text)
                    if packages:
                        outside[path] = packages
        links = LinkResolver(declarations, modules)
        return RepositoryMap(
            name=self._name,
            files=tuple(paths),
            modules=modules,
            owners=self._owners(paths, modules),
            links=links.links(),
            includes=tuple(includes),
            briefs=briefs,
            documents=documents,
            packages=links.packages(),
            outside=outside,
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
