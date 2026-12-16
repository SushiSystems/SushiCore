# sushi_fetch.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The setup step that clones each pinned Sushi library no directory or sibling provides."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Sequence, final

from sushicore.deps_fragment import SushiPin

from .default_console import console_or_default
from .dependency_home import DependencyHome
from .git_client import IGitClient
from .install_context import InstallContext
from .step import Step
from .step_result import StepResult
from .sushi_sources import SourceKind, directory_variable, fetched_dir, resolve
from .tree_removal import discard_tree, remove_tree

_log = logging.getLogger(__name__)

#: Where every Sushi library is cloned from; ``{name}`` is its lower-case name.
K_REPOSITORY_URL = "https://github.com/sushisystems/{name}.git"


@final
class FetchSushiSourcesStep(Step):
    """Clones each pinned Sushi library at its tag and refuses a commit off the pin."""

    name = "fetch Sushi libraries"

    def __init__(self, root: Path, pins: Sequence[SushiPin], git: IGitClient, console: Any = None) -> None:
        """Hold the checkout *root*, its *pins*, the *git* to clone with and the *console*."""
        console = console_or_default(console, "FetchSushiSourcesStep")
        self._console = console
        self._root = root
        self._pins = list(pins)
        self._git = git

    def run(self, ctx: InstallContext) -> StepResult:
        """Fetch every pin that needs it; FAILED on the first clone or commit that fails."""
        fetched = 0
        for pin in self._pins:
            found = resolve(self._root, pin.name, pin.version, home=ctx.home)
            if found is not None and found.kind is not SourceKind.FETCHED:
                _log.info("%s comes from the %s %s", pin.name, found.kind.value, found.path)
                continue
            if found is not None and self._git.head(found.path) == pin.commit:
                continue
            if not self._fetch(pin, ctx.dry_run, ctx.home):
                return StepResult.FAILED
            fetched += 1
        return StepResult.OK if fetched else StepResult.SKIPPED

    def _fetch(self, pin: SushiPin, dry_run: bool, home: DependencyHome) -> bool:
        """Clone *pin* into its folder under *home* and keep it only when HEAD is the pinned commit."""
        destination = fetched_dir(pin.name, pin.version, home=home)
        if destination.exists() and not dry_run:
            remove_tree(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        url = K_REPOSITORY_URL.format(name=pin.name)
        if not self._git.clone_tag(url, pin.version, destination, dry_run):
            self._console.error(
                f"Fetching {pin.name} {pin.version} failed: git could not clone the "
                f"tag {pin.version} of {url}. Clone it yourself and set "
                f"{directory_variable(pin.name)} to the checkout.")
            discard_tree(destination)
            return False
        if dry_run:
            return True
        head = self._git.head(destination)
        if head != pin.commit:
            outcome = ("the clone was removed" if discard_tree(destination)
                       else f"the clone could not be removed, so delete {destination}")
            self._console.error(f"{pin.name} {pin.version} is at commit {head or '(unknown)'}, "
                          f"and the fragment pins {pin.commit}; {outcome}.")
            return False
        _log.info("fetched %s %s into %s", pin.name, pin.version, destination)
        return True
