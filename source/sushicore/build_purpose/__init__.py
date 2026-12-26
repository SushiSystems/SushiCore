# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Says whether what a build makes stays on this machine or is given away.

The reasoning is in docs/design/BUILD_PURPOSE/README.md.
"""

from __future__ import annotations

from .purpose import Purpose
from .purpose_rule import K_RUNS_ON_FIELD, K_RUNS_ON_VARIABLE, choose_purpose, default_purpose
from .purpose_switch import K_RUNS_ON_FLAG, PurposeSwitch
from .runs_on_option import runs_on_option

__all__ = [
    "K_RUNS_ON_FIELD", "K_RUNS_ON_FLAG", "K_RUNS_ON_VARIABLE", "Purpose", "PurposeSwitch",
    "choose_purpose", "default_purpose", "runs_on_option",
]
