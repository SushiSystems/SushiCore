# program_cases.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Keeps the suites each test program holds, so a filtered run starts the programs that can match.

A run no filter narrowed writes them to `suites.json`; source/sushicore/testing/README.md, "The suites
of a program", holds the format.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path

from ..files import Files
from .gtest_filter import intersect_filters, positive_patterns
from .result_files import ResultFileError, case_names
from .shard_registrations import ShardRegistration, shard_registrations
from .shards import program_executable

#: The version of the listing this module writes, and the only one it reads.
K_FORMAT_VERSION = 1

#: The cases of a program that one group of shards runs: the program and the filter they register.
SuiteGroup = tuple[str, str]


def suites_file(tree: Path) -> Path:
    """Return the file that lists the suites each program of *tree* holds."""
    return tree / "Testing" / "suites.json"


def suite_keys(suite: str) -> tuple[str, ...]:
    """Return the names a filter can reach *suite* by: the whole one, then each ``/`` part of it."""
    return tuple(dict.fromkeys((suite, *suite.split("/"))))


def executable_modified_time(files: Files, path: Path) -> float | None:
    """Return the modification time of *path*, or of *path* with ``.exe`` when only that is known.

    None when neither is known.
    """
    for candidate in (path, path.with_name(path.name + ".exe")):
        seconds = files.modified_time(candidate)
        if seconds is not None:
            return seconds
    return None


def record_suites(tree: Path, results: Path, files: Files) -> None:
    """List the suites of each group whose shards all wrote a result file into the folder *results*.

    Call it after a run no case filter narrowed. The entries of every other group stay as they are.
    """
    groups: dict[SuiteGroup, list[ShardRegistration]] = {}
    for shard in shard_registrations(tree, files):
        groups.setdefault((shard.program, shard.size_filter), []).append(shard)
    entries = _read_entries(tree, files)
    for (program, size_filter), shards in groups.items():
        built = _built(program, tree, files)
        suites = _suites_of((results / f"{shard.name}.xml" for shard in shards), files)
        if built is not None and suites is not None:
            entries[(program, size_filter)] = {"program": program, "size_filter": size_filter,
                                               "built": built, "suites": sorted(suites)}
    listing = {"format_version": K_FORMAT_VERSION, "groups": [entries[key] for key in sorted(entries)]}
    files.write_text(suites_file(tree), json.dumps(listing, indent=2) + "\n")


def listed_suites(tree: Path, files: Files) -> dict[SuiteGroup, frozenset[str]]:
    """Return the suites of each listed group, by :func:`suite_keys`.

    A group whose program was built again since, or has no executable, gets no entry, and neither does
    any group of a file that cannot be read or has another version. A caller treats those as unknown.
    """
    return {group: frozenset(key for suite in entry["suites"] for key in suite_keys(suite))
            for group, entry in _read_entries(tree, files).items()
            if entry["built"] == _built(group[0], tree, files)}


def every_pattern_is_listed(tree: Path, user_filter: str, files: Files) -> bool:
    """Return whether each pattern of *user_filter* reaches a suite the runs of *tree* listed.

    The entry of a program that was built again since counts too. A pattern that reaches none asks for
    a suite no run has seen, which any program may hold, through a DLL or a device found since.
    """
    keys = {key for entry in _read_entries(tree, files).values()
            for suite in entry["suites"] for key in suite_keys(suite)}
    return all(any(intersect_filters(f"{key}.*", pattern) is not None for key in keys)
               for pattern in positive_patterns(user_filter))


def may_hold_a_case(suites: frozenset[str] | None, user_filter: str) -> bool:
    """Return whether a group with the given *suites* can hold a case *user_filter* selects.

    A group whose suites are not known (None or empty) may hold one, so it is never skipped on
    missing data. A key is a whole suite name or one ``/`` part of it; a part only adds a pattern, so
    it can start a program needlessly and never skips one.
    """
    if not suites:
        return True
    return any(intersect_filters(f"{key}.*", user_filter) is not None for key in suites)


def _built(program: str, tree: Path, files: Files) -> float | None:
    """Return the modification time of the executable of *program*, or None when it is not known."""
    executable = program_executable(tree, program, files)
    return executable_modified_time(files, executable) if executable is not None else None


def _suites_of(results: Iterable[Path], files: Files) -> set[str] | None:
    """Return the suites the GoogleTest files *results* name, or None when one is missing or unreadable."""
    suites: set[str] = set()
    for path in results:
        if not files.is_file(path):
            return None
        try:
            suites.update(name.split(".")[0] for name in case_names(files.read_text(path)))
        except ResultFileError:
            return None
    return suites


def _read_entries(tree: Path, files: Files) -> dict[SuiteGroup, Mapping[str, object]]:
    """Return the entries of the listing of *tree* by group, none when it is of no use."""
    path = suites_file(tree)
    if not files.is_file(path):
        return {}
    try:
        listing = json.loads(files.read_text(path))
        if listing["format_version"] != K_FORMAT_VERSION:
            return {}
        return {(entry["program"], entry["size_filter"]): {
                    "program": entry["program"], "size_filter": entry["size_filter"],
                    "built": entry["built"], "suites": [str(suite) for suite in entry["suites"]]}
                for entry in listing["groups"]}
    except (ValueError, KeyError, TypeError):
        return {}
