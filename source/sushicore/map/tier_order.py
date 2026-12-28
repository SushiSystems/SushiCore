# tier_order.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Ranks the module folders of a repository by the tier order its settings declare."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import final


K_SETTINGS_PATH = "tools/settings.py"
K_MODULES_FOLDER = "modules"
K_PROGRAMS_FOLDER = "applications"


@final
@dataclass(frozen=True, slots=True)
class TierOrder:
    """Holds the tiers of `modules/`, the lowest first; the domain tiers share one rank."""

    tiers: tuple[str, ...] = ()
    domains: tuple[str, ...] = ()

    @classmethod
    def from_settings(cls, text: str) -> TierOrder:
        """Returns the order the settings file *text* declares, read without running it."""
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return cls()
        found: dict[str, tuple[str, ...]] = {}
        for node in tree.body:
            named = node.targets[0] if isinstance(node, ast.Assign) else getattr(
                node, "target", None
            )
            value = getattr(node, "value", None)
            if not isinstance(named, ast.Name) or not isinstance(value, ast.Tuple):
                continue
            found[named.id] = tuple(
                item.value for item in value.elts
                if isinstance(item, ast.Constant) and isinstance(item.value, str)
            )
        return cls(found.get("K_TIER_ORDER", ()), found.get("K_DOMAIN_TIERS", ()))

    def tier_of(self, directory: str) -> str:
        """Returns the tier a module folder lies in, or an empty string when it lies in none."""
        parts = directory.split("/")
        if not self.tiers:
            return ""
        if parts[0] == K_PROGRAMS_FOLDER:
            return K_PROGRAMS_FOLDER
        if parts[0] == K_MODULES_FOLDER and len(parts) > 2 and parts[1] in self.tiers:
            return parts[1]
        return ""

    def is_upward(self, source: str, target: str) -> bool:
        """Returns whether a dependency between two module folders goes against the order."""
        first, second = self._rank(source), self._rank(target)
        if first is None or second is None:
            return False
        across = self.tier_of(source) != self.tier_of(target)
        return second > first or (across and second == first)

    def _rank(self, directory: str) -> int | None:
        """Returns the height of a folder's tier; the programs stand above every tier."""
        tier = self.tier_of(directory)
        if not tier:
            return None
        if tier == K_PROGRAMS_FOLDER:
            return len(self.tiers)
        if tier in self.domains:
            return min(self.tiers.index(domain) for domain in self.domains if domain in self.tiers)
        return self.tiers.index(tier)
