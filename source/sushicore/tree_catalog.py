# tree_catalog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds every kind of build tree one CLI makes, and gives the ones a filter selects.

The reasoning is in docs/design/TREE_VARIANTS/README.md, "What clean selects".
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import final

from .tree_name import TreeName
from .tree_variants import TreeVariants


@final
@dataclass(frozen=True, slots=True)
class TreeKind:
    """What a tree is built as, whatever compiles it.

    Attributes:
        build_type: The CMake build type, in any case.
        sanitizer: The word of the sanitizer; empty without one.
        features: The words of the features, in the order the CLI declares.
    """

    build_type: str
    sanitizer: str = ""
    features: tuple[str, ...] = ()

    def built_with(self, compiler: str) -> TreeName:
        """Returns the name of the tree of this kind that *compiler* builds."""
        return TreeName(compiler, self.build_type, self.sanitizer, self.features)


@final
@dataclass(frozen=True, slots=True)
class TreeCatalog:
    """The kinds of tree one CLI makes, by the options that choose them.

    Attributes:
        types: The kinds each value of `--type` stands for. One is usual; a CLI whose `--type`
            names a tree gives the kind of each build type.
        sanitizers: The word in a tree's name for each value of `--sanitize`.
        variants: The features a tree can be built with, each chosen by a flag of its word.
    """

    types: Mapping[str, Sequence[TreeKind]]
    sanitizers: Mapping[str, str] = field(default_factory=dict)
    variants: TreeVariants = TreeVariants()

    @staticmethod
    def of_build_types(names: Sequence[str]) -> dict[str, tuple[TreeKind, ...]]:
        """Returns the `types` of a CLI whose `--type` takes the build types *names*."""
        return {name: (TreeKind(name),) for name in names}

    def select(self, types: Collection[str] = (), sanitizers: Collection[str] = (),
               features: Collection[str] = ()) -> list[TreeKind]:
        """Returns the kinds the options select; every kind when none is given.

        A type without a sanitizer or a feature selects the plain tree alone. A sanitizer or a
        feature without a type selects its tree of every type.
        """
        kinds = [kind for name in types or self.types for kind in self.types[name]]
        plain = [kind for kind in kinds if not kind.sanitizer]
        if not (types or sanitizers or features):
            instrumented = [replace(kind, sanitizer=word)
                            for word in self.sanitizers.values() for kind in plain]
            return [self._with(kind, chosen) for chosen in self.variants.selections()
                    for kind in [*kinds, *instrumented]]
        if sanitizers:
            kinds = [replace(kind, sanitizer=self.sanitizers[name])
                     for name in sanitizers for kind in plain]
        elif not types:
            kinds = plain
        return [self._with(kind, features) for kind in kinds]

    def _with(self, kind: TreeKind, features: Collection[str]) -> TreeKind:
        """Returns *kind* with the words of *features* after its own."""
        return replace(kind, features=(*kind.features, *self.variants.words(features)))
