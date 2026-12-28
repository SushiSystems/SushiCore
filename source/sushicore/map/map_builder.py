# map_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds the dependency map of a repository from its build files and its sources."""

from __future__ import annotations

import posixpath
from collections.abc import Iterable, Sequence
from typing import final

from .cmake_targets import CMakeDeclarations, CMakeTargetReader, DeclaredTarget
from .languages import K_LANGUAGES
from .link_resolver import LinkResolver
from .model import Include, Module, ModuleKind, RepositoryMap
from .repository_files import RepositoryFiles
from .source_language import LanguageMaker, SourceLanguage
from .tier_order import K_SETTINGS_PATH, TierOrder


#: What the map shows beside the build files and the files of a language.
K_SHOWN_SUFFIXES = frozenset({".md", ".cmake", ".toml"})
K_CMAKE_NAME = "CMakeLists.txt"
K_DOCUMENT_LIMIT = 400_000


@final
class MapBuilder:
    """Turns the files of one repository into a `RepositoryMap`."""

    def __init__(
        self, files: RepositoryFiles, name: str, languages: Sequence[LanguageMaker] = K_LANGUAGES
    ) -> None:
        """Keeps the files to read, the repository's *name* and the languages it may hold."""
        self._files = files
        self._name = name
        self._languages = languages
        self._reader = CMakeTargetReader()

    def build(self) -> RepositoryMap:
        """Reads the repository and returns its modules, files and dependency edges."""
        listed = self._files.paths()
        declarations = [
            self._reader.read(path, self._files.read(path))
            for path in listed
            if posixpath.basename(path) == K_CMAKE_NAME
        ]
        modules = self._modules(declarations)
        languages = [make(listed, modules) for make in self._languages]
        paths = [path for path in listed if self._is_shown(path, languages)]
        for language in languages:
            modules |= language.modules()
        includes: list[Include] = []
        briefs: dict[str, str] = {}
        documents: dict[str, str] = {}
        outside: dict[str, frozenset[str]] = {}
        for path in paths:
            if posixpath.splitext(path)[1] == ".md":
                documents[path] = self._files.read(path)[:K_DOCUMENT_LIMIT]
                continue
            language = next((one for one in languages if one.reads(path)), None)
            if language is None:
                continue
            text = self._files.read(path)
            if brief := language.brief_of(text):
                briefs[path] = brief
            includes.extend(language.includes_of(path, text))
            if packages := language.packages_of(path, text):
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
            delivered=links.delivered(),
            opened=links.opened(),
            tiers=TierOrder.from_settings(self._files.read(K_SETTINGS_PATH))
            if K_SETTINGS_PATH in paths else TierOrder(),
        )

    def _is_shown(self, path: str, languages: Sequence[SourceLanguage]) -> bool:
        """Returns whether *path* belongs on the map: code, build files and documents."""
        return (
            posixpath.basename(path) == K_CMAKE_NAME
            or posixpath.splitext(path)[1] in K_SHOWN_SUFFIXES
            or any(language.reads(path) for language in languages)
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
                has_program=ModuleKind.PROGRAM in kinds,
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
