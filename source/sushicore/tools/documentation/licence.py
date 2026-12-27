# licence.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the licence a repository's source files carry from tools/settings.py.

The checker of license blocks and the writer of them share this one description, so neither names
a holder, a licence text or an address of its own.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import ModuleType


from sushicore.tools import repo_settings as settings  # noqa: E402


@dataclass(frozen=True, slots=True)
class Licence:
    """Holds the holder, the addresses, the licence text and the project name of one repository.

    An empty *project* names no project, and the block's project row is then not checked.
    *file_lines* holds, by path, the licence rows of a file that is not under the repository's licence.
    """

    holder: str
    company: str
    site: str
    open_lines: tuple[str, ...]
    closed_lines: tuple[str, ...]
    open_box_lines: tuple[str, ...]
    closed_box_lines: tuple[str, ...]
    closed: bool
    project: str = ""
    file_lines: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    def of_file(self, path: str) -> Licence:
        """Returns the licence of the file at *path*, absolute or from the root: its own rows, else the repository's."""
        for name, rows in self.file_lines.items():
            if path == name or path.endswith(f"/{name}"):
                return replace(self, open_lines=rows, closed_lines=rows, open_box_lines=rows, closed_box_lines=rows)
        return self

    @property
    def copyright_line(self) -> re.Pattern[str]:
        """Returns the pattern of the copyright row of a file."""
        return re.compile(r"^Copyright \(c\) \d{4}-present " + re.escape(self.holder) + "$")

    @property
    def copyright_shape(self) -> str:
        """Returns the copyright row as a message shows it."""
        return f"Copyright (c) <year>-present {self.holder}"

    @property
    def hash_lines(self) -> tuple[str, ...]:
        """Returns the licence rows of the `#` form for the repository's openness."""
        return self.closed_lines if self.closed else self.open_lines

    @property
    def box_lines(self) -> tuple[str, ...]:
        """Returns the licence rows of the boxed form for the repository's openness."""
        return self.closed_box_lines if self.closed else self.open_box_lines

    @property
    def reserved_line(self) -> re.Pattern[str]:
        """Returns the pattern of a row that only this repository's own licence text may hold."""
        pattern = r"^(Licensed under|All rights reserved)"
        return re.compile(f"{pattern}|{re.escape(self.company)}" if self.company else pattern)

    @property
    def own_rows(self) -> frozenset[str]:
        """Returns every licence row the writer owns: open and closed in both forms, and those of single files."""
        rows = (*self.open_lines, *self.closed_lines, *self.open_box_lines, *self.closed_box_lines,
                *(row for lines in self.file_lines.values() for row in lines))
        return frozenset(row.strip() for row in rows if row.strip())


def from_module(module: ModuleType, folder_name: str = "") -> Licence | None:
    """Returns the licence a settings module describes, or None when it names no holder.

    The project is K_LICENSE_PROJECT of the settings, else *folder_name*, the name of the repository folder.
    """
    holder: str = getattr(module, "K_LICENSE_HOLDER", "")
    if not holder:
        return None
    return Licence(
        holder=holder,
        company=getattr(module, "K_LICENSE_COMPANY", ""),
        site=getattr(module, "K_LICENSE_SITE", ""),
        open_lines=tuple(getattr(module, "K_LICENSE_OPEN_LINES", ())),
        closed_lines=tuple(getattr(module, "K_LICENSE_CLOSED_LINES", ())),
        open_box_lines=tuple(getattr(module, "K_LICENSE_OPEN_BOX_LINES", ())),
        closed_box_lines=tuple(getattr(module, "K_LICENSE_CLOSED_BOX_LINES", ())),
        closed=bool(getattr(module, "K_CLOSED", False)),
        project=getattr(module, "K_LICENSE_PROJECT", "") or folder_name,
        file_lines={path: tuple(rows) for path, rows in getattr(module, "K_LICENSE_FILE_LINES", {}).items()},
    )


def load(environ: dict[str, str] | os._Environ[str] = os.environ) -> Licence | None:
    """Returns the licence the settings describe, or None when they name no holder.

    The project falls back to the name of the folder that holds the settings *environ* leads to.
    """
    folder = settings.settings_path(Path.cwd().resolve(), environ).parent.parent
    return from_module(settings, folder.name)


K_UNSET_MESSAGE = "tools/settings.py sets no K_LICENSE_HOLDER, so the license block rules cannot run"
