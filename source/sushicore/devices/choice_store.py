# choice_store.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Keeps the choice of a person between runs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol, final

from .choice_text import read_choice, write_choice
from .device_choice import DeviceChoice
from .errors import ChoiceFormatError, DevicesError

#: The name of the file, in the folder of the person's Sushi settings.
K_CHOICE_FILE = "devices.txt"


class ChoiceStore(Protocol):
    """Reads and writes one person's choice."""

    def read(self) -> DeviceChoice:
        """Return the choice, an empty one when the person made none.

        Raises:
            ChoiceFormatError: When what is stored cannot be read.
        """
        ...

    def write(self, choice: DeviceChoice) -> None:
        """Replace the stored choice with *choice*."""
        ...

    def where(self) -> str:
        """Return where the choice is, for a message."""
        ...


@final
class FileChoiceStore:
    """Keeps the choice in a file."""

    def __init__(self, path: Path) -> None:
        """Keep the *path* of the file; it need not exist."""
        self._path = path

    def read(self) -> DeviceChoice:
        """Return the choice of the file, an empty one when there is no file."""
        try:
            return read_choice(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return DeviceChoice()
        except UnicodeDecodeError as error:
            raise ChoiceFormatError(f"it is not UTF-8 text: {error}") from error
        except OSError as error:
            raise DevicesError(f"{self.where()} cannot be read: {error}") from error

    def write(self, choice: DeviceChoice) -> None:
        """Write the file whole beside the old one and put it in its place."""
        draft = self._path.with_name(self._path.name + ".new")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            draft.write_text(write_choice(choice), encoding="utf-8", newline="\n")
            os.replace(draft, self._path)
        except OSError as error:
            raise DevicesError(f"{self.where()} cannot be written: {error}") from error

    def where(self) -> str:
        """Return the path of the file."""
        return self._path.as_posix()
