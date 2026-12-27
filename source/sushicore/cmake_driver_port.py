# cmake_driver_port.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The port a CLI drives cmake and ctest through, with the build-tree reads it needs."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Protocol, Sequence

from .cmake_tool_config import CMakeToolConfig


class CMakeDriverPort(Protocol):
    """What a CLI asks of a CMake driver: the commands, and what a build tree holds.

    :class:`sushicore.cmake_driver.CMakeDriver` runs real commands over real trees;
    :class:`sushicore.cmake_driver_memory.MemoryCMakeDriver` keeps its trees in memory.
    """

    def cmake(self, cfg: CMakeToolConfig) -> str:
        """Returns the cmake executable: the configured path if set, else 'cmake'."""

    def ctest(self, cfg: CMakeToolConfig) -> str:
        """Returns the ctest executable: the configured path if set, else 'ctest'."""

    def tree_exists(self, build_dir: Path) -> bool:
        """Returns whether a build tree is at *build_dir*."""

    def cached_value(self, build_dir: Path, entry: str) -> str | None:
        """Returns the value the tree's cache holds for *entry*, or None."""

    def configured_generator(self, build_dir: Path) -> str | None:
        """Returns the generator the tree at *build_dir* was configured with, or None."""

    def needs_configure(self, build_dir: Path, generator: str, *,
                        expect: Mapping[str, str] | None = None,
                        root: Path | None = None) -> bool:
        """Returns whether *build_dir* must be configured before it can be built."""

    def configure(self, args: Sequence[str], cwd: Path,
                  env: Mapping[str, str] | None = None) -> int:
        """Runs a configure whose argv the caller assembled and returns its exit code.

        The argv gains SushiCore's CMake modules on ``CMAKE_MODULE_PATH``.
        """

    def compile(self, cfg: CMakeToolConfig, build_dir: Path, cwd: Path,
                env: Mapping[str, str] | None, *,
                config: str | None = None, targets: Sequence[str] = (),
                jobs: int | None = None, keep_going: bool = False) -> int:
        """Brings a configured tree up to date and returns the build's exit code.

        With *keep_going* a failed step does not stop the steps that do not need it.
        """

    def ctest_run(self, cfg: CMakeToolConfig, build_dir: Path, env: Mapping[str, str] | None, *,
                  label_regex: str | None = None, exclude_label_regex: str | None = None,
                  filter: str | None = None,
                  repeat: int = 0, jobs: int | None = None,
                  config: str | None = None, output_junit: Path | None = None,
                  shuffle_seed: int | None = None, gtest_filter: str | None = None,
                  resource_spec_file: Path | None = None) -> int:
        """Runs the tests of *build_dir* and returns ctest's exit code."""

    def clean_tree(self, build_dir: Path) -> None:
        """Removes *build_dir*, or raises ``CleanTreeError`` when it is still there."""

    def doxygen(self, cfg: CMakeToolConfig, doxyfile: Path, cwd: Path,
                env: Mapping[str, str] | None, *, install_hint: str = ...) -> int:
        """Runs Doxygen over *doxyfile* and returns its exit code, or 1 when it cannot run."""
