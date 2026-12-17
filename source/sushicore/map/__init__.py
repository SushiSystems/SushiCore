# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads who depends on whom from a CMake repository and shows it as a zoomable map."""

from __future__ import annotations

from .commands import create_map_app, register_map_command

__all__ = ["create_map_app", "register_map_command"]
