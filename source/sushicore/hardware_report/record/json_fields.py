# json_fields.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the members of one JSON object by type, and names the place of the first refusal."""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping
from typing import Any, final

from ..errors import ReportFormatError


@final
class JsonFields:
    """Reads one JSON object; a missing, unknown or mistyped member raises with its path."""

    def __init__(self, value: Any, path: str, keys: Collection[str]) -> None:
        """Keeps the object at *path*, which may hold only *keys*.

        Raises:
            ReportFormatError: The value is no object, or it holds another key.
        """
        self._path = path
        if not isinstance(value, dict):
            raise ReportFormatError(f"{path} is not an object")
        unknown = sorted(set(value) - set(keys))
        if unknown:
            raise ReportFormatError(f"{path} holds the unknown key '{unknown[0]}'")
        self._members: Mapping[str, Any] = value

    def has(self, key: str) -> bool:
        """Returns whether the member is there and not null."""
        return self._members.get(key) is not None

    def text(self, key: str) -> str:
        """Returns a member that is a text."""
        value = self._member(key)
        if not isinstance(value, str):
            raise self._refused(key, "a text")
        return value

    def whole(self, key: str) -> int:
        """Returns a member that is a whole number."""
        value = self._member(key)
        if isinstance(value, bool) or not isinstance(value, int):
            raise self._refused(key, "a whole number")
        return value

    def number(self, key: str) -> float:
        """Returns a member that is a finite number."""
        return self._finite(key, self._member(key))

    def flag(self, key: str) -> bool:
        """Returns a member that is true or false."""
        value = self._member(key)
        if not isinstance(value, bool):
            raise self._refused(key, "true or false")
        return value

    def numbers(self, key: str) -> tuple[float, ...]:
        """Returns a member that is a list of finite numbers."""
        return tuple(self._finite(f"{key}[{i}]", v) for i, v in enumerate(self._list(key)))

    def texts(self, key: str) -> tuple[str, ...]:
        """Returns a member that is a list of texts."""
        values = self._list(key)
        if not all(isinstance(value, str) for value in values):
            raise self._refused(key, "a list of texts")
        return tuple(values)

    def mapping(self, key: str) -> dict[str, Any]:
        """Returns a member that is an object, its keys as they are."""
        value = self._member(key)
        if not isinstance(value, dict):
            raise self._refused(key, "an object")
        return value

    def child(self, key: str, keys: Collection[str]) -> "JsonFields":
        """Returns the reader of a member that is an object holding only *keys*."""
        return JsonFields(self._member(key), f"{self._path}.{key}", keys)

    def children(self, key: str, keys: Collection[str]) -> list["JsonFields"]:
        """Returns the reader of each object of a member that is a list of them."""
        return [JsonFields(value, f"{self._path}.{key}[{i}]", keys)
                for i, value in enumerate(self._list(key))]

    def _member(self, key: str) -> Any:
        """Returns the member, or raises when it is missing."""
        if key not in self._members:
            raise ReportFormatError(f"{self._path} has no '{key}'")
        return self._members[key]

    def _list(self, key: str) -> list[Any]:
        """Returns a member that is a list."""
        value = self._member(key)
        if not isinstance(value, list):
            raise self._refused(key, "a list")
        return value

    def _finite(self, key: str, value: Any) -> float:
        """Returns *value* as a finite number."""
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise self._refused(key, "a finite number")
        return float(value)

    def _refused(self, key: str, wanted: str) -> ReportFormatError:
        """Returns the error that says the member is not *wanted*."""
        return ReportFormatError(f"{self._path}.{key} is not {wanted}")
