# map_session.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads one repository for a map command and answers what every command asks of it."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import final

from ..app_window import Window
from .accepted_findings import AcceptedFindings, SortedFindings
from .change_history import ChangeHistory
from .dependency_analysis import DependencyAnalysis
from .errors import MapError
from .evidence import Evidence
from .finding import FindingRule
from .map_builder import MapBuilder
from .problem_finder import K_RULES, find_problems
from .repository_files import RepositoryFiles


@final
class MapSession:
    """Holds what the commands of one `map` group share: the repository, its history, the output."""

    def __init__(
        self,
        project_root: Callable[[], Path],
        report: Callable[[str], None],
        window: Window,
        files: Callable[[Path], RepositoryFiles],
        history: Callable[[Path], ChangeHistory],
    ) -> None:
        """Keeps where to read and where to show; nothing is read before a command asks."""
        self.project_root = project_root
        self.report = report
        self.window = window
        self._files = files
        self._history = history

    def analysis(self) -> DependencyAnalysis:
        """Returns the dependencies of the repository the command runs in."""
        root = self.project_root()
        return DependencyAnalysis(MapBuilder(self._files(root), root.name).build())

    def evidence(self) -> Evidence:
        """Returns the dependencies with the change history the rules also read."""
        return Evidence(self.analysis(), self._history(self.project_root()).commits())

    def findings(
        self, evidence: Evidence, rules: Sequence[FindingRule] = K_RULES
    ) -> SortedFindings:
        """Returns what *rules* find in *evidence*, the accepted findings apart.

        Raises:
            AcceptedFindingsError: When the repository's list of accepted findings is wrong.
        """
        known = AcceptedFindings.of(
            self._files(self.project_root()), {rule.card.name for rule in K_RULES}
        )
        return known.sort(find_problems(evidence, rules), {rule.card.name for rule in rules})

    @contextmanager
    def failing(self) -> Iterator[None]:
        """Prints an error of the map raised inside and ends the command with status 1."""
        import typer

        try:
            yield
        except MapError as error:
            self.report(str(error))
            raise typer.Exit(1) from error
