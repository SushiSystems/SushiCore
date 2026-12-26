# tree_variants.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names a build tree by the features it is built with, and keeps each tree to its name.

The reasoning is in docs/guides/CLI_INTEGRATION.md.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import final

from .build_tree import tree_dir
from .cmake_cache import cached_value
from .errors import ConfigError

#: The name of the tree with no sanitizer and no feature.
K_PLAIN_NAME = "default"

_K_TRUE_VALUES = frozenset({"ON", "TRUE", "YES", "Y", "1"})


@dataclass(frozen=True, slots=True)
class TreeFeature:
    """One switch of a build that gives the tree a name of its own.

    Attributes:
        word: The word in the tree's name, and the flag of `clean` without its dashes.
        variable: The CMake cache variable the switch sets.
        flag: What a person types to build the tree; `--<word>` when empty.
    """

    word: str
    variable: str
    flag: str = ""

    @property
    def spelled(self) -> str:
        """Returns what a person types to build a tree with the feature."""
        return self.flag or f"--{self.word}"


@final
@dataclass(frozen=True, slots=True)
class TreeVariants:
    """The features one CLI builds with, in the order their words take in a tree's name."""

    features: tuple[TreeFeature, ...] = ()

    def name(self, base: str, enabled: Collection[str] = ()) -> str:
        """Returns the tree name of *base* with the words of *enabled*; *base* when none is."""
        words = [feature.word for feature in self.features if feature.word in enabled]
        if not words:
            return base
        return "-".join(words if base == K_PLAIN_NAME else [base, *words])

    def directory(self, root: Path, base: str, build_type: str,
                  enabled: Collection[str] = ()) -> Path:
        """Returns `build/<name>-<type>` under *root* for *base* with *enabled*."""
        return tree_dir(root, self.name(base, enabled), build_type)

    def folder(self, folder: str, enabled: Collection[str] = ()) -> str:
        """Returns the variant of *folder*, a folder name that already ends in its build type."""
        base, _, build_type = folder.rpartition("-")
        return f"{self.name(base, enabled)}-{build_type}"

    def selections(self) -> list[tuple[str, ...]]:
        """Returns every set of enabled words a tree can have, the empty set first."""
        words = [feature.word for feature in self.features]
        return [chosen for size in range(len(words) + 1) for chosen in combinations(words, size)]

    def defines(self, enabled: Collection[str] = ()) -> list[str]:
        """Returns one `VARIABLE=ON` or `VARIABLE=OFF` entry for every declared feature."""
        return [f"{feature.variable}={'ON' if feature.word in enabled else 'OFF'}"
                for feature in self.features]

    def build_flags(self, enabled: Collection[str] = ()) -> list[str]:
        """Returns what a person types after `build` to build with *enabled*."""
        return [feature.spelled for feature in self.features if feature.word in enabled]

    def clean_flags(self, enabled: Collection[str] = ()) -> list[str]:
        """Returns the flags of `clean` that select the trees built with *enabled*."""
        return [f"--{feature.word}" for feature in self.features if feature.word in enabled]

    def refuse_defines(self, defines: Sequence[str]) -> None:
        """Raises ConfigError when a `VAR=VALUE` entry of *defines* sets a feature variable."""
        by_variable = {feature.variable: feature for feature in self.features}
        for define in defines:
            feature = by_variable.get(define.split("=", 1)[0].split(":", 1)[0])
            if feature is not None:
                raise ConfigError(f"-D {define}: {feature.variable} is set with "
                                  f"{feature.spelled}, which picks the tree built with it")

    def refuse_another_variant(
            self, build_dir: Path, enabled: Collection[str], clean_command: str,
            read: Callable[[Path, str], str | None] = cached_value) -> None:
        """Raises ConfigError when the cache of *build_dir* holds other feature values.

        Args:
            clean_command: The command that removes *build_dir*, named in the message.
            read: Returns what the cache of a tree holds for an entry, or None.
        """
        for feature in self.features:
            cached = read(Path(build_dir), feature.variable)
            if cached is None:
                continue
            cached_on = cached.upper() in _K_TRUE_VALUES
            if cached_on != (feature.word in enabled):
                state = "with" if cached_on else "without"
                raise ConfigError(f"{build_dir} is configured {state} {feature.spelled}, which "
                                  f"is not what its name says. Remove it with `{clean_command}`.")
