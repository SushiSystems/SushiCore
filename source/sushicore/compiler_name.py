# compiler_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gives a C++ compiler the word that stands for it in the name of a build tree.

The reasoning is in docs/design/TREE_VARIANTS/README.md, "The name of a tree".
"""

from __future__ import annotations

import os
import re
import shutil
import sys
from collections.abc import Callable

_K_CLANG = "clang"
_K_GCC = "gcc"
_K_ICX = "icx"
_K_MSVC = "msvc"
_K_OTHER = "cxx"

#: Every word :func:`compiler_name` can give, the last one for a compiler no row below knows.
K_COMPILER_NAMES = (_K_CLANG, _K_GCC, _K_ICX, _K_MSVC, _K_OTHER)

_K_SPELLINGS = (
    (_K_CLANG, re.compile(r"clang")),
    (_K_GCC, re.compile(r"g\+\+|gcc")),
    (_K_ICX, re.compile(r"^ic(x|px)")),
    (_K_MSVC, re.compile(r"^cl(\.exe)?$")),
)


def compiler_name(compiler: str, *, generator: str | None = None,
                  is_windows: bool = sys.platform == "win32",
                  which: Callable[[str], str | None] = shutil.which,
                  resolve: Callable[[str], str] = os.path.realpath) -> str:
    """Returns the word of `K_COMPILER_NAMES` for the program *compiler*.

    Args:
        compiler: The path or the bare name of the C++ compiler; empty when CMake picks one, which
            is MSVC on Windows and the `c++` of the path elsewhere.
        generator: The CMake generator, empty for the default one. Visual Studio, the default on
            Windows, builds with MSVC whatever *compiler* is; None when that cannot be.
        is_windows: Whether the build runs on Windows.
        which: Finds a program on the path.
        resolve: Follows the links of a path, since `c++` is a link to a compiler with a name.
    """
    if is_windows and (not compiler or _is_visual_studio(generator)):
        return _K_MSVC
    chosen = compiler or which("c++") or ""
    for spelling in (chosen, resolve(chosen) if chosen else ""):
        for word, pattern in _K_SPELLINGS:
            if pattern.search(re.split(r"[\\/]", spelling)[-1].lower()):
                return word
    return _K_OTHER


def _is_visual_studio(generator: str | None) -> bool:
    """Tells whether *generator*, a choice made on Windows, is Visual Studio."""
    return generator == "" or (generator or "").startswith("Visual Studio")
