# speller.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the acronyms one name spells wrongly."""

from __future__ import annotations

import re
import typing
from collections.abc import Mapping

K_WORD = r"[A-Z]{2,}s(?![a-z])|[A-Z]+(?![a-z])\d*|[A-Z][a-z]+\d*|[a-z]+\d*|\d+"


@typing.final
class Speller:
    """Judges the words of a name against the spelling each acronym takes."""

    def __init__(self, spellings: Mapping[str, str]) -> None:
        """Builds the word pattern, with the mixed-case spellings kept whole."""
        self._spellings = dict(spellings)
        mixed = sorted((word for word in spellings.values() if not word.isupper()), key=len, reverse=True)
        kept = f"(?:{'|'.join(map(re.escape, mixed))})(?![a-z])|" if mixed else ""
        self._word = re.compile(kept + K_WORD)

    def wrong_words(self, name: str) -> list[tuple[str, str]]:
        """Returns each capitalised word of *name* that is an acronym, with the spelling it takes.

        A lower case word passes, as `body_id` and the first word of `httpClient` must.
        """
        found = []
        for word in self._word.findall(name):
            if len(word) < 2 or not (word[0].isupper() and word[1].islower()):
                continue
            right = self._right_spelling(word)
            if right is not None and right != word:
                found.append((word, right))
        return found

    def _right_spelling(self, word: str) -> str | None:
        """Returns the spelling *word* takes, alone, before digits or as a plural, or None."""
        lower = word.lower()
        if lower in self._spellings:
            return self._spellings[lower]
        letters = lower.rstrip("0123456789")
        if letters != lower and letters in self._spellings:
            return self._spellings[letters] + lower[len(letters):]
        if lower.endswith("s") and lower[:-1] in self._spellings:
            return self._spellings[lower[:-1]] + "s"
        return None
