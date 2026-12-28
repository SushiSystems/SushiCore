# compiler_identity.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The former place of the reader of a compiler's intel/llvm commit."""

from __future__ import annotations

from sushicore.moved_name import moved_attribute

#: Each name that left this module and the module that holds it now.
K_MOVED = {"read_intel_llvm_commit": "sushicore.provision.toolchains.compiler_identity"}


def __getattr__(name: str) -> object:
    """Return a name that moved to another module, with a deprecation warning."""
    return moved_attribute(globals(), K_MOVED, name)
