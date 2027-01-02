# cli_console.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Builds a CLI's console on first use instead of on import.

The reasoning is in the overview document in the version history, section `cli_console`.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Callable, Sequence, final

from .console import Console
from .errors import ProjectRootNotFoundError

_ATTRS = frozenset({
    "console",
    "info", "success", "warn", "error",
    "command", "header", "fail_panel", "accent", "theme",
    "table", "progress", "result", "prompt",
    "is_machine",
})


@final
class LazyConsole:
    """Builds a :class:`~sushicore.console.Console` on first attribute access.

    *config_dir* is the CLI's resolver for its ``cli/`` directory, called on first use; when it
    raises :class:`~sushicore.errors.ProjectRootNotFoundError` the console has no config sources.
    *machine* selects the JSON renderer and is read once, at the first build.
    *extra_sources* returns config files outside that directory, such as a workspace's
    ``workspace.toml``; they sit below the directory's own files.
    """

    __slots__ = ("_config_dir", "_console", "_extra_sources", "machine")

    def __init__(self, config_dir: Callable[[], Path],
                 extra_sources: Callable[[], Sequence[Path]] | None = None) -> None:
        """Remember the config-dir resolver and any extra files; nothing is built yet."""
        self._config_dir = config_dir
        self._extra_sources = extra_sources
        self._console = None
        self.machine = False

    @property
    def built(self) -> bool:
        """Whether the console has been materialised yet. For tests."""
        return self._console is not None

    def sources(self) -> Sequence[Path]:
        """The config files to layer, lowest precedence first; the extra files only outside a checkout."""
        extra = list(self._extra_sources()) if self._extra_sources is not None else []
        try:
            cfg_dir = self._config_dir()
        except ProjectRootNotFoundError:
            return extra
        except SystemExit:
            warnings.warn("a config_dir that raises SystemExit is deprecated; raise "
                          "sushicore.errors.ProjectRootNotFoundError", DeprecationWarning,
                          stacklevel=2)
            return extra
        return [*extra, cfg_dir / "config.toml", cfg_dir / "config.local.toml"]

    def get(self) -> Console:
        """Return the console, building it once on first call."""
        if self._console is None:
            from .console_builder import build_console

            self._console = build_console(self.sources(), machine=self.machine)
        return self._console

    def attribute(self, name: str) -> object:
        """Resolve *name* against the console. Wire as a module ``__getattr__``."""
        if name in _ATTRS:
            console = self.get()
            return console.console if name == "console" else getattr(console, name)
        raise AttributeError(f"no console attribute {name!r}")
