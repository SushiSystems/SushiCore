# relation_text.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Writes one dependency between two modules as a line of text."""

from __future__ import annotations

from .dependency_analysis import Relation
from .model import Location, RepositoryMap


def line_of(relation: Relation) -> Location | None:
    """Returns the line that makes *relation*: its first include, else its CMake line."""
    return relation.first_include or (relation.link.where if relation.link else None)


def relation_line(relation: Relation, other: str, repository: RepositoryMap) -> str:
    """Returns one line about *relation*, naming the module at *other*."""
    parts = [f"{relation.includes} includes" if relation.includes else "no includes"]
    if relation.link is None:
        parts.append("not declared")
    else:
        parts.append("public" if relation.link.public else "private")
    name = repository.modules[other].name
    return f"  {name:<32} {', '.join(parts):<28} {line_of(relation) or ''}"
