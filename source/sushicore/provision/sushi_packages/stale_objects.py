# stale_objects.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Cleans a consumer's build tree when the packages it links are not the ones it was built against."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping, final

from .built_digests import IDigestRecord
from .package_builder import Run
from .package_error import PackageError
from .package_set import PackageSet

#: The file a configured CMake tree holds; a tree without it has no object to clean.
K_CACHE_FILE = "CMakeCache.txt"


@final
class StaleObjectGuard:
    """Runs the clean target of a tree whose recorded package digests differ from the resolved ones.

    A consumer reads package headers through a stable link whose path never changes, so when the
    link moves to another digest the build tool may keep objects compiled against the old headers.
    A tree compiled before any record was kept counts as built against unknown digests.
    """

    def __init__(self, record: IDigestRecord, run: Run, cmake: str = "cmake") -> None:
        """Bind the guard to the record of each tree and to what runs the clean target.

        Args:
            record: Reads and writes the digests a tree was built against.
            run: Runs the clean command.
            cmake: The CMake command that drives the tree's build tool.
        """
        self._record = record
        self._run = run
        self._cmake = cmake

    def prepare(self, tree: Path, packages: PackageSet, env: Mapping[str, str]) -> bool:
        """Clean *tree* when its recorded digests are not those of *packages*, then record them.

        Call it after the configure and before the build.

        Args:
            env: The environment the clean target runs in, the build's own.

        Returns:
            Whether the clean target ran.

        Raises:
            PackageError: The clean target failed; the old record stays, so the next build
                cleans again.
        """
        digests = packages.digests()
        if self._record.read(tree) == digests:
            return False
        cleaned = (tree / K_CACHE_FILE).is_file()
        if cleaned:
            command = [self._cmake, "--build", str(tree), "--target", "clean"]
            code = self._run(command, tree, env)
            if code != 0:
                raise PackageError(f"`{' '.join(command)}` failed with exit {code}; the objects "
                                   f"of {tree} may hold headers of another package.")
        self._record.save(tree, digests)
        return cleaned
