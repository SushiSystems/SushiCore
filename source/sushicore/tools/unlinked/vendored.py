# vendored.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The former place of the vendored folder names."""

from __future__ import annotations

from sushicore.moved_name import moved_attribute

#: Each name that left this module and the module that holds it now.
K_MOVED = {name: "sushicore.vendored_paths" for name in ("K_VENDORED_SEGMENTS", "is_vendored_path")}


def __getattr__(name: str) -> object:
    """Return a name that moved to another module, with a deprecation warning."""
    return moved_attribute(globals(), K_MOVED, name)
