# git_trust_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The doctor check that git trusts a module's checkout, and the command that makes it trust one."""

from __future__ import annotations

from pathlib import Path

from .check_result import CheckResult
from .check_state import State
from .function_check import FunctionCheck
from .git_client import IGitClient
from .head_state import HeadState


def trust_fix(checkout: Path) -> str:
    """Return the command that makes git trust *checkout* for the current user."""
    return f"git config --global --add safe.directory {checkout.resolve().as_posix()}"


def git_trust_check(root: Path, git: IGitClient) -> FunctionCheck:
    """Return a check failing when git refuses *root* because another user owns it.

    Args:
        root: The checkout of the module the doctor runs for.
        git: Reads the checkout's HEAD.
    """
    def fn() -> CheckResult:
        """Read HEAD and report a refusal with the command that lifts it."""
        reading = git.read_head(root)
        if reading.state is HeadState.UNTRUSTED:
            return CheckResult(State.FAIL, f"git refuses {root}: another user owns it",
                               trust_fix(root))
        if reading.state is HeadState.UNREADABLE:
            return CheckResult(State.SKIP, f"{root} has no readable HEAD: {reading.message}")
        return CheckResult(State.OK, str(root))
    return FunctionCheck("git trust", "build", True, fn)
