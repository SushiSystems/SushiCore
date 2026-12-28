# test_check_module_graph.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what the module graph checker reports, on repositories held in memory."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.tools.layering.check_module_graph import K_TABLE, collect, judge


K_ROOT = Path("repo")
K_LIST = "tools/accepted_findings.toml"
K_PUBLISHED = "modules/b/include/b/b.hpp"


class _MemoryFiles:
    """Serves a dictionary of path to text as the files of a repository."""

    def __init__(self, contents: dict[str, str]) -> None:
        """Keeps *contents*, the text of each file by its path."""
        self._contents = contents

    def paths(self) -> list[str]:
        """Returns the paths held, sorted."""
        return sorted(self._contents)

    def read(self, path: str) -> str:
        """Returns the text held for *path*."""
        return self._contents[path]


def _library(name: str, needs: str = "") -> dict[str, str]:
    """Returns the build file and the published header of a library that declares *needs*."""
    depends = f" PUBLIC_DEPENDS {needs}" if needs else ""
    return {f"modules/{name}/CMakeLists.txt": f"acme_add_module(NAME {name}{depends})\n",
            f"modules/{name}/include/{name}/{name}.hpp": "\n"}


def _reaching(include: str) -> dict[str, str]:
    """Returns `a`, whose source holds the lines *include*, and `b` with a private header."""
    return {**_library("a", "b"), **_library("b"),
            "modules/a/source/a.cpp": include, "modules/b/source/b/secret.hpp": "\n"}


def _accepting(names: str) -> dict[str, str]:
    """Returns a list that accepts the private reach between *names*."""
    return {K_LIST: f'format_version = 1\n[[accepted]]\nrule = "private-reach"\n'
                    f'names = {names}\nreason = "until b publishes it"\n'}


def _issues(contents: dict[str, str]) -> list[tuple[str, str, int]]:
    """Returns the rule, the file and the line of everything the checker reports."""
    graph = judge(K_ROOT, _MemoryFiles(contents))
    return [(name, issue.path.relative_to(K_ROOT).as_posix(), issue.line)
            for name, rule in K_TABLE.items() for issue in rule(graph)]


def _spelled(*modules: str) -> dict[str, str]:
    """Returns the module `a` at the first of *modules*, which reaches by a relative path into the second."""
    first, second = modules
    return {f"{first}/CMakeLists.txt": "acme_add_module(NAME a)\n",
            f"{second}/CMakeLists.txt": "acme_add_module(NAME b)\n",
            f"{first}/source/a.cpp": '#include "../../b/source/secret.hpp"\n',
            f"{second}/include/b/b.hpp": "\n", f"{second}/source/secret.hpp": "\n"}


K_REACH = "#include <b/secret.hpp>\n"
K_CONDITIONAL = "#ifdef X\n#include <b/secret.hpp>\n#endif\n"
K_PAIR = '["modules/a", "modules/b"]'


@pytest.mark.small
@pytest.mark.parametrize(("contents", "expected"), [
    (_reaching(K_REACH), [("private_reach", "modules/a/source/a.cpp", 1)]),
    (_reaching(K_CONDITIONAL), []),
    (_reaching(""), []),
    ({**_reaching(K_REACH), **_accepting(K_PAIR)}, []),
    ({**_reaching(""), **_accepting(K_PAIR)}, [("accepted_findings", K_LIST, 1)]),
    ({**_reaching(K_CONDITIONAL), **_accepting(K_PAIR)}, []),
    ({**_reaching(K_REACH), K_LIST: ""},
     [("private_reach", "modules/a/source/a.cpp", 1), ("accepted_findings", K_LIST, 1)]),
], ids=["a private header", "one only some builds read", "an unused link alone", "accepted",
        "accepted and gone", "accepted and read by some builds", "a list without a version"])
def test_the_checker_reports_what_the_lines_prove_and_the_list_does_not_accept(contents, expected):
    """Fails on a proven finding, on a stale entry and on a list it cannot read, and on nothing else."""
    assert _issues(contents) == expected


@pytest.mark.small
@pytest.mark.parametrize(("contents", "expected"), [
    (_spelled("modules/low/a", "modules/low/b"), []),
    (_spelled("tools/a", "tools/b"), [("private_reach", "tools/a/source/a.cpp", 1)]),
], ids=["below modules/<tier>/", "elsewhere"])
def test_the_checker_leaves_a_reach_to_the_layering_checker_where_that_reports_it(contents, expected):
    """Reports a relative path into another module only outside the folders check_layering judges."""
    assert _issues(contents) == expected


@pytest.mark.small
def test_the_checker_reports_two_modules_that_include_each_other():
    """Reports the circle once, and the circle of the two headers in it once."""
    contents = {**_library("a", "b"), **_library("b", "a"),
                "modules/a/include/a/a.hpp": "#include <b/b.hpp>\n",
                K_PUBLISHED: "#include <a/a.hpp>\n"}
    assert [name for name, _, _ in _issues(contents)] == ["module_cycle", "header_cycle"]


@pytest.mark.medium
def test_collect_reads_a_repository_from_the_disk(tmp_path):
    """Judges the files below a folder and skips a path that is no folder."""
    for relative, text in _reaching(K_REACH).items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (graph,) = collect([tmp_path, tmp_path / "absent"])
    assert [finding.card.name for finding in graph.findings.standing] == ["private-reach"]
