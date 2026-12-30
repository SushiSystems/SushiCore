# packed_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the tree a packing command takes, and the build that makes it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import final

from ..build_purpose import Purpose, PurposeSwitch
from ..build_tree import tree_dir
from ..former_tree_name import K_FORMER_PLAIN_NAME, former_name
from ..tree_name import TreeName
from .config import ProvisionConfig


def plain_name(cfg: ProvisionConfig) -> str:
    """Returns the former name of the plain tree, whatever *cfg* holds."""
    del cfg
    return K_FORMER_PLAIN_NAME


@final
@dataclass(frozen=True, slots=True)
class PackedTree:
    """How a CLI names the tree it packs when the command line names none.

    Args:
        switch: How the project hears what it is built for; None where every machine gets the same.
        compiler: Returns the word a tree's name starts with from the settings: the SYCL
            toolchain, or the word of the compiler in a CLI that chooses none.
        name: Deprecated, for a CLI that gives no *compiler*: returns the former name of the tree,
            before the words of the switch.
    """

    switch: PurposeSwitch | None = None
    compiler: Callable[[ProvisionConfig], str] | None = None
    name: Callable[[ProvisionConfig], str] = plain_name

    def folder(self, root: Path, cfg: ProvisionConfig, build_type: str, purpose: Purpose) -> Path:
        """Returns the tree of *build_type* built for *purpose* under *root*."""
        features = self.switch.words(purpose) if self.switch is not None else ()
        if self.compiler is None:
            return tree_dir(root, former_name(self.name(cfg), features), build_type)
        return TreeName(self.compiler(cfg), build_type, features=features).directory(root)

    def build_command(self, program: str, build_type: str, purpose: Purpose) -> str:
        """Returns the command that makes the tree of :meth:`folder`."""
        command = f"{program} build --type {build_type.lower()}"
        if self.switch is None or not self.switch.words(purpose):
            return command
        return f"{command} {self.switch.feature.spelled}"
