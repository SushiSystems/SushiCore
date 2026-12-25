# sanitizer_flags.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds the AddressSanitizer flags the toolchains share."""

from __future__ import annotations

from ..toolchain_search import ToolchainSearch

#: The flags of a compiler with one pass.
K_ASAN_FLAGS = ("-fsanitize=address,undefined -fno-sanitize-recover=undefined "
                "-fno-omit-frame-pointer -g -O1")

#: The flags of a clang++ on Windows, given to its host pass.
K_ASAN_FLAGS_WINDOWS = (
    "-Xarch_host -fsanitize=address -fsanitize-address-use-after-return=never "
    "-fno-omit-frame-pointer -g -O1 -D_DISABLE_STL_ANNOTATION=1")


def clang_sanitizer_flags(search: ToolchainSearch) -> str:
    """Return the flags of a clang++ on the platform of *search*."""
    return K_ASAN_FLAGS_WINDOWS if search.windows else K_ASAN_FLAGS


def host_pass_only(flags: str) -> str:
    """Return *flags* with each sanitizer flag given to the host pass of a SYCL compiler alone."""
    return " ".join(f"-Xarch_host {flag}"
                    if flag.startswith(("-fsanitize", "-fno-sanitize")) else flag
                    for flag in flags.split())
