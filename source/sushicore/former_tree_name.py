# former_tree_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Gives the name releases before 0.33.0 gave a build tree, by which one on the disk is found.

The reasoning is in docs/design/TREE_VARIANTS/README.md, "Trees of the former names".
"""

from __future__ import annotations

from collections.abc import Sequence

#: The former name of the tree with no sanitizer, no feature and no toolchain in it.
K_FORMER_PLAIN_NAME = "default"

#: The toolchains a former name says. It says no other compiler, and so not Intel's DPC++ either.
_K_NAMED_TOOLCHAINS = frozenset({"adaptivecpp", "oneapi", "sushisycl"})


def former_base(base: str, compiler: str) -> str:
    """Returns the former tree name of *base*, `default` or a sanitizer, built with *compiler*."""
    if compiler not in _K_NAMED_TOOLCHAINS:
        return base
    return compiler if base == K_FORMER_PLAIN_NAME else f"{base}-{compiler}"


def former_name(base: str, features: Sequence[str]) -> str:
    """Returns the former tree name of *base* with the words of *features*."""
    if not features:
        return base
    return "-".join(features if base == K_FORMER_PLAIN_NAME else [base, *features])


def read_former_folder(folder: str) -> tuple[str, str]:
    """Returns the word and the build type of *folder*, a former name with one word or `default`.

    The word is empty for `default` and for a toolchain, which stand for no kind of tree.
    """
    word, _, build_type = folder.rpartition("-")
    return "" if word == K_FORMER_PLAIN_NAME or word in _K_NAMED_TOOLCHAINS else word, build_type


def former_folders(compiler: str, build_type: str, sanitizer: str = "",
                   features: Sequence[str] = ()) -> tuple[str, ...]:
    """Returns the former folders of `build/` for these four, whose names end in the build type.

    A CLI put the words of the features after the toolchain; SushiEngine put them before it.
    """
    base = sanitizer or K_FORMER_PLAIN_NAME
    names = (former_name(former_base(base, compiler), features),
             former_base(former_name(base, features), compiler))
    return tuple(f"{name}-{build_type.lower()}" for name in dict.fromkeys(names))
