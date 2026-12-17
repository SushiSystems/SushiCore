# sample_repository.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides a repository held in memory for the dependency map's tests."""

from __future__ import annotations


class MemoryRepositoryFiles:
    """Serves a dictionary of path to text as the files of a repository."""

    def __init__(self, contents: dict[str, str]) -> None:
        """Keeps *contents*, the text of each file by its repository-relative path."""
        self._contents = contents

    def paths(self) -> list[str]:
        """Returns the paths held, sorted."""
        return sorted(self._contents)

    def read(self, path: str) -> str:
        """Returns the text held for *path*."""
        return self._contents[path]


def two_tier_sample() -> dict[str, str]:
    """Returns a repository where `app` uses `scene`, `scene` uses `core` and nobody uses `audio`."""
    return {
        "CMakeLists.txt": "add_subdirectory(modules)\n",
        "modules/core/CMakeLists.txt": "acme_add_module(NAME core SOURCES core.cpp)\n",
        "modules/core/include/core/id.hpp": "// @brief Names an entity.\n",
        "modules/core/README.md": "# core\n",
        "modules/scene/CMakeLists.txt": "acme_add_module(NAME scene PUBLIC_DEPENDS core)\n",
        "modules/scene/include/scene/node.hpp": "#include <core/id.hpp>\n",
        "modules/audio/CMakeLists.txt": "acme_add_module(NAME audio PRIVATE_DEPENDS core)\n",
        "modules/audio/include/audio/clip.hpp": "#include <vector>\n",
        "app/CMakeLists.txt": "add_executable(app main.cpp)\ntarget_link_libraries(app PRIVATE acme_scene)\n",
        "app/main.cpp": "#include <scene/node.hpp>\n#include <core/id.hpp>\n",
    }
