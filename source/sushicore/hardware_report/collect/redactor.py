# redactor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Takes the names of a person and of a computer out of a text."""

from __future__ import annotations

import getpass
import logging
import platform
import re
from collections.abc import Mapping
from pathlib import Path
from typing import final

_log = logging.getLogger(__name__)

#: A shorter name is left alone: replacing it would tear ordinary words apart.
K_SHORTEST_NAME = 3


@final
class Redactor:
    """Replaces each private text with what it stands for, whatever its case or its slashes."""

    def __init__(self, private: Mapping[str, str]) -> None:
        """Keeps *private*, what is written in place of each text; the longest is replaced first."""
        ordered = sorted((text for text in private if len(text) >= K_SHORTEST_NAME),
                         key=len, reverse=True)
        self._rules = [(_pattern(text), private[text]) for text in ordered]

    def clean(self, text: str) -> str:
        """Returns *text* with every private text replaced."""
        for pattern, stand_in in self._rules:
            text = pattern.sub(lambda _, written=stand_in: written, text)
        return text


def machine_redactor(suite_root: Path) -> Redactor:
    """Returns what hides the user's name, their home folder, the computer's name and *suite_root*."""
    private = {str(suite_root): "<suite>", str(Path.home()): "<home>",
               platform.node(): "<computer>"}
    try:
        private[getpass.getuser()] = "<user>"
    except (OSError, KeyError, ImportError) as error:
        _log.debug("the account has no name to hide: %s", error)
    return Redactor(private)


def _pattern(text: str) -> re.Pattern[str]:
    """Returns what finds *text* as a whole word, with either kind of slash in a path."""
    parts = (re.escape(part) for part in re.split(r"[\\/]+", text))
    return re.compile(r"(?<!\w)" + r"[\\/]+".join(parts) + r"(?!\w)", re.IGNORECASE)
