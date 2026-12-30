# processor_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The doctor check that says which driver makes the processor a SYCL device."""

from __future__ import annotations

from collections.abc import Callable

from .check_result import CheckResult
from .check_state import State
from .dependency_home import DependencyHome
from .fragments import IDependencySource
from .function_check import FunctionCheck
from .opencl_processors import OpenClProcessor
from .processor_driver_state import read_processor_driver_state
from .processor_stage import declares_processor_driver
from .selection import derive


def processor_check(source: IDependencySource, platform: str, home: DependencyHome | None, fix: str,
                    read_processors: Callable[[], tuple[OpenClProcessor, ...]],
                    chosen: str = "") -> FunctionCheck:
    """Return a check warning when no OpenCL driver runs on the processor.

    Args:
        home: The home a fetched driver is looked for in; the default home when ``None``.
        fix: The command that fetches one.
        read_processors: Lists the processors the machine's OpenCL drivers report.
        chosen: The toolchain the module's settings select, or ''.
    """
    def fn() -> CheckResult:
        if not declares_processor_driver(source, platform):
            return CheckResult(State.OK, "no module declares a driver for it")
        if not derive(source, {chosen: True}, chosen=chosen).opencl_processor:
            return CheckResult(State.OK, f"{chosen} runs on it without a driver")
        state = read_processor_driver_state(platform, home, read_processors)
        if state.is_device:
            return CheckResult(State.OK, state.describe())
        return CheckResult(State.WARN, state.describe(), fix)
    return FunctionCheck("processor", "build", False, fn)
