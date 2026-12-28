# unused_module.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the libraries no shipped code depends on."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from typing import final

from ..evidence import Evidence
from ..finding import Finding, RuleCard, Severity
from ..model import ModuleKind


K_BUILD_FILE = "CMakeLists.txt"


@final
class UnusedModuleRule:
    """Reports each library that only its own tests use, or that nothing uses.

    A library the tests of other modules use is a test helper and is left out.
    """

    card = RuleCard(
        name="unused-module",
        severity=Severity.WASTE,
        title="A library no shipped code uses",
        why=(
            "It is compiled, tested and maintained, and no program or other library would miss "
            "it."
        ),
        remedy=(
            "Connect it to the code it was written for or delete it; keep it when another "
            "repository uses it."
        ),
    )

    def find(self, evidence: Evidence) -> Iterable[Finding]:
        """Yields one finding for each library, the one with the most files first."""
        repository = evidence.repository
        sizes = Counter(repository.owners.values())
        users = self._users(evidence)
        for directory in evidence.analysis.shipped():
            module = repository.modules[directory]
            is_library = module.kind is ModuleKind.LIBRARY and not module.has_program
            if not is_library or directory in repository.delivered:
                continue
            found = users.get(directory, set())
            tests = {user for user in found if evidence.is_test_file(user)}
            if tests != found or not all(evidence.is_own_test(user, directory) for user in found):
                continue
            by = "only its own tests use it" if found else "nothing uses it"
            yield Finding(self.card, (directory,), f"{module.name}, {sizes[directory]} files: {by}",
                          (module.declared_at,), sizes[directory])

    def _users(self, evidence: Evidence) -> dict[str, set[str]]:
        """Returns, per module folder, the files outside it that include it or link it."""
        owners = evidence.repository.owners
        users: dict[str, set[str]] = {}
        for link in evidence.repository.links:
            users.setdefault(link.target, set()).add(f"{link.source}/{K_BUILD_FILE}")
        for include in evidence.repository.includes:
            target = owners.get(include.target)
            if target and owners.get(include.source) != target:
                users.setdefault(target, set()).add(include.source)
        return users
