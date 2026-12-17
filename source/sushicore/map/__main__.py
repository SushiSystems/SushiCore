# __main__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs the dependency map in the current directory, for a repository with no command line."""

from __future__ import annotations

from pathlib import Path

from .commands import create_map_app


def main() -> None:
    """Runs the `map` application on the working directory."""
    create_map_app(program="sushicore", project_root=Path.cwd, invocation="python -m sushicore.map")()


if __name__ == "__main__":
    main()
