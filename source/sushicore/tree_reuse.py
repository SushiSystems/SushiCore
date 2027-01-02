# tree_reuse.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Refuses a build tree CMake cannot configure again, so a build never removes one.

The reasoning is in the build trees document in the version history, section `tree_reuse`.
"""

from __future__ import annotations

import os
from pathlib import Path

from .cmake_cache import same_path
from .cmake_driver_port import CMakeDriverPort
from .errors import ConfigError

#: The generators a tree configured with the platform default can hold.
_K_DEFAULT_GENERATOR_FAMILIES = ("Visual Studio", "Unix Makefiles", "Xcode")


def refuse_unreusable_tree(driver: CMakeDriverPort, build_dir: Path, *, generator: str,
                           root: Path, program: str) -> None:
    """Raises ConfigError when CMake cannot configure *build_dir* again for this build.

    CMake cannot change a tree's generator in place, cannot move a tree to another source folder
    and does not accept a tree whose own folder was renamed or moved. The build says so and leaves
    the tree to `<program> clean`; every other difference is configured in place.

    Args:
        generator: The generator this build wants; empty is the platform default.
        root: The folder this build configures CMake from.
        program: The CLI's name, which the message points at.
    """
    if not driver.tree_exists(build_dir):
        return
    configured = driver.configured_generator(build_dir)
    if configured is not None and _is_another_generator(configured, generator):
        raise ConfigError(
            f"{build_dir} was configured with {configured}, and this build uses "
            f"{generator or 'the platform default'}. CMake cannot change that in place. "
            f"Remove the tree with `{program} clean` (it lists the trees and removes them with "
            f"--yes), then build again.")
    home = driver.cached_value(build_dir, "CMAKE_HOME_DIRECTORY")
    if home and not same_path(home, str(root)):
        raise ConfigError(
            f"{build_dir} was configured for {home}, and this build configures {root}. CMake cannot "
            f"move a tree to another source folder. Remove the tree with `{program} clean` (it "
            f"lists the trees and removes them with --yes), then build again.")
    made_in = driver.cached_value(build_dir, "CMAKE_CACHEFILE_DIR")
    if made_in and not _is_same_folder(made_in, build_dir):
        raise ConfigError(
            f"{build_dir} was configured as {made_in} and has been renamed or moved since. CMake "
            f"accepts a tree only where it was configured. Give the tree its old path back, or remove "
            f"it with `{program} clean` (it lists the trees and removes them with --yes), then build "
            f"again.")


def _is_same_folder(recorded: str, build_dir: Path) -> bool:
    """Tells whether *recorded* leads to *build_dir*, through a link or another drive name too."""
    if same_path(recorded, str(build_dir.absolute())):
        return True
    return os.path.isdir(recorded) and build_dir.is_dir() and os.path.samefile(recorded, build_dir)


def _is_another_generator(configured: str, wanted: str) -> bool:
    """Tells whether *configured* is a generator other than *wanted*; empty is the default."""
    if wanted == "":
        return not configured.startswith(_K_DEFAULT_GENERATOR_FAMILIES)
    return configured != wanted
