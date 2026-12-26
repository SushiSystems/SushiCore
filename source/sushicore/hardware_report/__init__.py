# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Measures the devices of a machine into one file and shows where kernels are slow on them."""

from __future__ import annotations

from .commands import create_report_app, register_report_command
from .suite_source import SuiteSource

__all__ = ["SuiteSource", "create_report_app", "register_report_command"]
