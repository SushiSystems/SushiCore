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
from ..tree_variants import K_PLAIN_NAME, TreeVariants
from .config import ProvisionConfig


def plain_name(cfg: ProvisionConfig) -> str:
    """Returns the name of the tree with no sanitizer and no feature, whatever *cfg* holds."""
    del cfg
    return K_PLAIN_NAME


@final
@dataclass(frozen=True, slots=True)
class PackedTree:
    """How a CLI names the tree it packs when the command line names none.

    Args:
        switch: How the project hears what it is built for; None where every machine gets the same.
        name: Returns the tree's name from the settings, before the words of the switch; a CLI
            that builds with several SYCL toolchains names the tree of the chosen one.
    """

    switch: PurposeSwitch | None = None
    name: Callable[[ProvisionConfig], str] = plain_name

    def folder(self, root: Path, cfg: ProvisionConfig, build_type: str, purpose: Purpose) -> Path:
        """Returns the tree of *build_type* built for *purpose* under *root*."""
        if self.switch is None:
            return TreeVariants().directory(root, self.name(cfg), build_type)
        variants = TreeVariants((self.switch.feature,))
        return variants.directory(root, self.name(cfg), build_type, self.switch.words(purpose))

    def build_command(self, program: str, build_type: str, purpose: Purpose) -> str:
        """Returns the command that makes the tree of :meth:`folder`."""
        command = f"{program} build --type {build_type.lower()}"
        if self.switch is None or not self.switch.words(purpose):
            return command
        return f"{command} {self.switch.feature.spelled}"
