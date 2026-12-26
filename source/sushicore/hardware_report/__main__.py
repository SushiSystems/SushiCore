# __main__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads hardware reports in a folder with no command line of its own."""

from __future__ import annotations

from .commands import create_report_app


def main() -> None:
    """Runs the commands that need report files alone."""
    create_report_app(invocation="python -m sushicore.hardware_report")()


if __name__ == "__main__":
    main()
