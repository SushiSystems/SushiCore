# runs_on_option.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares ``--runs-on``, which says what one command builds for."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .purpose import Purpose
from .purpose_rule import K_RUNS_ON_FIELD, K_RUNS_ON_VARIABLE, default_purpose
from .purpose_switch import K_RUNS_ON_FLAG

if TYPE_CHECKING:
    import typer


def runs_on_option(command: str) -> "typer.models.OptionInfo":
    """Returns the default of the ``--runs-on`` parameter of *command*, an ``Optional[Purpose]``."""
    import typer

    return typer.Option(
        None, K_RUNS_ON_FLAG, case_sensitive=False,
        help=f"The machines the build is for: {' | '.join(purpose.value for purpose in Purpose)}. "
             f"Each has a tree of its own. Default: {K_RUNS_ON_VARIABLE}, else the "
             f"{K_RUNS_ON_FIELD} config key, else {default_purpose(command).value}.")
