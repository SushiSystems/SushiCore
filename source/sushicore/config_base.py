# config_base.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the build-tool config the Sushi CLIs share, and loads and writes it.

The reasoning is in the overview document in the version history, section `config_base`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Iterable, Type, TypeVar

from .environment import Environment
from .files import Files
from .toml_writer import write_toml_document
from .layered_toml import load_layered, read_toml


@dataclass
class ToolConfig:
    """Host build-tool paths shared by every Sushi* CLI.

    Empty string means "not pinned — discover it / resolve from PATH". A module
    that needs more (a SYCL toolchain, a sibling checkout) subclasses this and
    adds its own fields; the load/write helpers below operate on any subclass.
    """

    # The C++ compiler driving the build. Empty means "discover it".
    cxx: str = ""
    generator: str = "Ninja"
    #: Whether the build uses vcpkg. None means the config never said, which keeps today's lookup.
    use_vcpkg: bool | None = None

    # Tool roots / paths (mostly Windows-specific absolutes).
    vcpkg_root: str = ""
    vs_vcvars: str = ""
    ninja_exe: str = ""
    # Resolved from PATH when empty; see the overview document in the version history, config_base.
    cmake_exe: str = ""
    ctest_exe: str = ""
    # Resolved from CMAKE_RC_COMPILER's default when empty; see the overview document in the version history.
    rc_exe: str = ""
    pkgconf_exe: str = ""
    # Resolved from PATH when empty; see the overview document in the version history, config_base.
    doxygen_exe: str = ""
    # The compiler cache host compiles run through; see the build trees document in the version history, build_admission.
    ccache_exe: str = ""
    vcpkg_triplet: str = "x64-windows"

    # Run defaults. Subclasses override the default for their primary binary.
    target_bin: str = ""

    #: The job count of a build and a test run; 0 means the default of ``default_jobs``.
    build_jobs: int = 0

    # Derived at load time.
    platform: str = ""

    @property
    def is_windows(self) -> bool:
        """Reports whether the platform is Windows."""
        return self.platform == "windows"

    def expand(self, value: str) -> str:
        """Expand ~ and env vars in a path-like config value."""
        return os.path.expandvars(os.path.expanduser(value)) if value else value


C = TypeVar("C", bound=ToolConfig)


def load_tool_config(cls: Type[C], sources: Iterable[Path], plat: str,
                     env_map: dict[str, str],
                     bool_keys: Iterable[str] = ("use_vcpkg",),
                     int_keys: Iterable[str] = ("build_jobs",), *,
                     environment: Environment | None = None, files: Files | None = None) -> C:
    """Load *cls* from layered TOML sources, keeping only fields it declares.

    Args:
        cls: The ``ToolConfig`` subclass to instantiate.
        sources: Config files in ascending precedence (later wins).
        plat: Platform key selecting the ``[tool.<platform>]`` override.
        env_map: ``field -> ENV_VAR``; a set env var overrides that field.
        bool_keys: Fields to coerce from string to bool.
        int_keys: Fields to coerce from string to a whole number.
    """
    values = load_layered(sources, plat, env_map, bool_keys=bool_keys, int_keys=int_keys,
                            environment=environment, files=files)
    known = {f.name for f in fields(cls)}
    cfg = cls(**{k: v for k, v in values.items() if k in known})
    cfg.platform = plat
    return cfg


def write_tool_section(target: Path, updates: dict, header_lines: Iterable[str]) -> Path:
    """Merge *updates* into ``[tool]`` of *target* and rewrite the file.

    Every other top-level table already in the file — one this function was not
    asked to write — is carried through unchanged, so a caller sharing the file
    with another writer never loses that writer's data. Used to persist small,
    deliberate edits — e.g. the selected toolchain — while leaving the
    auto-discovered path tables and sibling tables untouched. Returns the path
    written.
    """
    doc = read_toml(target)
    tool = dict(doc.get("tool", {}))
    tool.update(updates)
    tables = dict(doc)
    tables["tool"] = tool
    return write_toml_document(target, tables, header_lines)
