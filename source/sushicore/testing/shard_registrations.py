# shard_registrations.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the shard registrations of a build tree out of its CTest test files."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import final

from ..files import Files
from .shards import test_file_texts

#: An ``add_test`` call of a generated CTest test file: the test's name and its quoted command line.
_K_ADD_TEST = re.compile(r'^[ 	]*add_test\((?:\[=\[(?P<name>[^\]]+)\]=\]|"(?P<qname>[^"]+)")\s+(?P<command>.*)\)\s*$', re.MULTILINE)

#: A ``set_tests_properties`` call of a generated CTest test file: the test's name and its properties.
_K_PROPERTIES = re.compile(r'^[ 	]*set_tests_properties\((?:\[=\[(?P<name>[^\]]+)\]=\]|"(?P<qname>[^"]+)")\s+PROPERTIES\s+(?P<properties>.*)\)\s*$',
                           re.MULTILINE)

#: One quoted word of a command line or one ``KEY "value"`` property.
_K_QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"')
_K_PROPERTY = re.compile(r'(?P<key>[A-Z_]+)\s+"(?P<value>(?:[^"\\]|\\.)*)"')

_K_FILTER = "--gtest_filter="
_K_OUTPUT = "--gtest_output="


@final
@dataclass(frozen=True, slots=True)
class ShardRegistration:
    """One CTest test that runs a share of a GoogleTest program's cases.

    Attributes:
        name: The CTest name, ``<program>.<size>_shard_<index>of<count>``.
        program: The test program the name carries.
        size_filter: The GoogleTest filter the shard registers for its size.
        labels: The CTest labels, the size and possibly ``quarantined``.
        needs_accelerator: Whether the shard declares ``RESOURCE_GROUPS``.
    """

    name: str
    program: str
    size_filter: str
    arguments: tuple[str, ...]
    environment: dict[str, str]
    labels: tuple[str, ...]
    timeout: float | None
    needs_accelerator: bool = False


def shard_registrations(tree: Path, files: Files) -> list[ShardRegistration]:
    """Return the shard registrations of the build tree *tree*, in the order its test files name them.

    A shard is a registered test that carries a ``--gtest_filter`` and ``GTEST_TOTAL_SHARDS``.
    """
    registered: list[ShardRegistration] = []
    seen: set[str] = set()
    for text in test_file_texts(tree, files):
        properties = {_name(found): _properties(found.group("properties"))
                      for found in _K_PROPERTIES.finditer(text)}
        for found in _K_ADD_TEST.finditer(text):
            shard = _shard(_name(found), _K_QUOTED.findall(found.group("command")),
                           properties.get(_name(found), {}))
            if shard is not None and shard.name not in seen:
                seen.add(shard.name)
                registered.append(shard)
    return registered


def untimed_tests(tree: Path, files: Files, labels: Collection[str]) -> list[str]:
    """Return the names of the tests of *tree* with one of *labels* and no ``TIMEOUT``, sorted."""
    untimed: set[str] = set()
    for text in test_file_texts(tree, files):
        for found in _K_PROPERTIES.finditer(text):
            properties = _properties(found.group("properties"))
            carried = properties.get("LABELS", "").split(";")
            if "TIMEOUT" not in properties and not set(carried).isdisjoint(labels):
                untimed.add(_name(found))
    return sorted(untimed)


def _properties(text: str) -> dict[str, str]:
    """Return the ``KEY "value"`` properties of a ``set_tests_properties`` call."""
    return {found.group("key"): found.group("value") for found in _K_PROPERTY.finditer(text)}


def _name(found: re.Match[str]) -> str:
    """Return the test name of a call, written in brackets or in quotes."""
    return found.group("name") or found.group("qname")


def _shard(name: str, command: list[str], properties: dict[str, str]) -> ShardRegistration | None:
    """Return the registration of *name* when it is a shard, or None."""
    environment = dict(item.partition("=")[::2] for item in properties.get("ENVIRONMENT", "").split(";") if item)
    filters = [word[len(_K_FILTER):] for word in command[1:] if word.startswith(_K_FILTER)]
    if "GTEST_TOTAL_SHARDS" not in environment or not filters or "." not in name:
        return None
    timeout = properties.get("TIMEOUT")
    return ShardRegistration(
        name=name, program=name.rpartition(".")[0], size_filter=filters[0],
        arguments=tuple(word for word in command[1:] if not word.startswith((_K_FILTER, _K_OUTPUT))),
        environment=environment, labels=tuple(label for label in properties.get("LABELS", "").split(";") if label),
        timeout=float(timeout) if timeout else None, needs_accelerator=bool(properties.get("RESOURCE_GROUPS")))
