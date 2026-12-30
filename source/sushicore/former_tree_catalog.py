# former_tree_catalog.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the tables `register_clean_command` took before 0.33.0 as a catalog of trees.

The reasoning is in docs/design/TREE_VARIANTS/README.md, "Trees of the former names".
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from .former_tree_name import read_former_folder
from .tree_catalog import TreeCatalog, TreeKind
from .tree_variants import TreeVariants


def former_catalog(names: Mapping[str | None, str], build_types: Sequence[str],
                   type_trees: Mapping[str, str],
                   named: Mapping[str, Callable[[Path], Sequence[Path]]],
                   variants: TreeVariants) -> TreeCatalog:
    """Returns the catalog that selects what these tables selected.

    Args:
        names: The former tree name of each sanitizer, ``None`` for the plain tree.
        build_types: The build types of the plain tree and of the sanitizer trees.
        type_trees: The former folder a type named outright, such as `asan-release`.
        named: The former folders a type stood for, from the checkout's root.
        variants: The features a tree can be built with.
    """
    types: dict[str, Sequence[TreeKind]] = dict(TreeCatalog.of_build_types(build_types))
    for name, folder in type_trees.items():
        base, build_type = read_former_folder(folder)
        types[name] = (TreeKind(build_type, sanitizer=base),)
    for name, folders in named.items():
        read = [read_former_folder(folder.name) for folder in folders(Path())]
        types[name] = tuple(TreeKind(build_type, features=(base,) if base else ())
                            for base, build_type in read)
    sanitizers = {name: word for name, word in names.items() if name is not None}
    return TreeCatalog(types, sanitizers, variants)
