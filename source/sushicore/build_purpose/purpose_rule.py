# purpose_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Decides what one command builds for: the command itself, the settings, then the option.

The reasoning is in docs/design/BUILD_PURPOSE/README.md, "Who decides".
"""

from __future__ import annotations

from ..errors import ConfigError
from .purpose import Purpose

#: The field of a CLI's settings that names the purpose; empty leaves it to the command.
K_RUNS_ON_FIELD = "runs_on"

#: The environment variable that outranks the settings, one for every Sushi CLI.
K_RUNS_ON_VARIABLE = "SUSHI_RUNS_ON"

#: The commands whose result is given away; every other command works for this machine.
K_GIVING_COMMANDS = frozenset({"package", "ship", "report kit"})


def default_purpose(command: str) -> Purpose:
    """Returns what *command*, such as ``build``, builds for when nobody says otherwise."""
    return Purpose.ANY_MACHINE if command in K_GIVING_COMMANDS else Purpose.THIS_MACHINE


def choose_purpose(command: str, setting: str = "", asked: Purpose | None = None) -> Purpose:
    """Returns what *command* builds for.

    Args:
        setting: The ``runs_on`` setting with the environment already applied over the files.
        asked: The value of ``--runs-on``, which outranks everything; None when it was not given.

    Raises:
        ConfigError: *setting* names no purpose.
    """
    if asked is not None:
        return asked
    if not setting:
        return default_purpose(command)
    try:
        return Purpose(setting.strip().lower())
    except ValueError:
        names = " or ".join(purpose.value for purpose in Purpose)
        raise ConfigError(f"{K_RUNS_ON_FIELD} is '{setting}'; it takes {names}, from the settings "
                          f"or from {K_RUNS_ON_VARIABLE}.") from None
