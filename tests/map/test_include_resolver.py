# test_include_resolver.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which file of a repository a spelled include resolves to."""

from __future__ import annotations

import pytest

from sushicore.map.include_resolver import IncludeResolver
from sushicore.map.model import Include


pytestmark = pytest.mark.small


def test_resolve_prefers_the_file_beside_the_source():
    """Resolves a relative spelling against the folder of the file that writes it."""
    resolver = IncludeResolver(["a/detail/x.hpp", "b/detail/x.hpp"])
    assert resolver.resolve("b/main.cpp", "detail/x.hpp") == "b/detail/x.hpp"


def test_resolve_finds_a_published_header_by_its_suffix():
    """Resolves a spelling to the file under an include folder that ends with it."""
    resolver = IncludeResolver(["m/core/include/core/id.hpp", "tests/fixtures/core/id.hpp"])
    assert resolver.resolve("app/main.cpp", "core/id.hpp") == "m/core/include/core/id.hpp"


def test_resolve_takes_the_nearest_of_two_equal_candidates():
    """Picks the candidate that shares the most folders with the including file."""
    resolver = IncludeResolver(["m/a/source/util/x.hpp", "m/b/source/util/x.hpp"])
    assert resolver.resolve("m/b/tests/deep/t.cpp", "util/x.hpp") == "m/b/source/util/x.hpp"


def test_resolve_refuses_to_guess_between_candidates_at_the_same_distance():
    """Returns nothing when two files fit equally well."""
    resolver = IncludeResolver(["m/a/x.hpp", "m/b/x.hpp"])
    assert resolver.resolve("other/t.cpp", "x.hpp") is None


def test_includes_of_reports_the_line_and_skips_system_headers():
    """Returns one edge per include that lands in the repository, with its line."""
    resolver = IncludeResolver(["core/id.hpp"])
    text = '#include <vector>\n  #  include "core/id.hpp"\n'
    assert resolver.includes_of("main.cpp", text) == [Include("main.cpp", "core/id.hpp", 2)]


def test_includes_of_skips_an_include_written_inside_a_raw_string():
    """Reads a template's `#include` as text, and keeps the line numbers after it."""
    resolver = IncludeResolver(["a/include/a/a.hpp", "b/include/b/b.hpp"])
    text = (
        "#include <a/a.hpp>\n"
        'const char* k_template = R"SOURCE(\n'
        "#include <b/b.hpp>\n"
        ')SOURCE";\n'
        "#include <b/b.hpp>\n"
    )
    found = resolver.includes_of("app/main.cpp", text)
    assert [(i.target, i.line) for i in found] == [("a/include/a/a.hpp", 1), ("b/include/b/b.hpp", 5)]


def test_packages_of_names_the_folders_included_from_outside_the_repository():
    """Returns the first folder of each include no file of the repository answers."""
    resolver = IncludeResolver(["a/include/a/a.hpp"])
    text = "#include <a/a.hpp>\n#include <Runtime/profiling/parts.hpp>\n#include <vector>\n"
    assert resolver.packages_of("app/main.cpp", text) == frozenset({"Runtime"})


@pytest.mark.parametrize(("text", "certain"), [
    ("#include <b/b.hpp>\n", True),
    ("#ifndef A_HPP\n#define A_HPP\n#include <b/b.hpp>\n#endif\n", True),
    ("#if X\n#endif\n#include <b/b.hpp>\n", True),
    ("#ifdef X\n#include <b/b.hpp>\n#endif\n", False),
    ("#ifndef A_HPP\n#define A_HPP\n#if X\n#include <b/b.hpp>\n#endif\n#endif\n", False),
    ("/*\n#include <b/b.hpp>\n*/\n", False),
    ("#include <b.hpp>\n", False),
], ids=["plain", "in the guard", "after a condition", "in a condition", "in both", "in a comment",
        "a bare name"])
def test_includes_of_is_certain_only_of_what_every_build_reads(text, certain):
    """Doubts an include a condition or a comment may leave out, or a system header may answer."""
    (include,) = IncludeResolver(["b/include/b/b.hpp"]).includes_of("a/a.hpp", text)
    assert include.certain is certain


def test_includes_of_is_not_certain_between_two_files_that_fit():
    """Takes the published header and says that the other one could answer too."""
    resolver = IncludeResolver(["b/include/b/b.hpp", "c/b/b.hpp"])
    (include,) = resolver.includes_of("a/a.hpp", "#include <b/b.hpp>\n")
    assert (include.target, include.certain) == ("b/include/b/b.hpp", False)


def test_includes_of_is_certain_of_a_quoted_file_beside_the_source():
    """Trusts the folder of the source, which a compiler searches first for a quoted name."""
    (include,) = IncludeResolver(["a/x.hpp", "b/x.hpp"]).includes_of("a/a.hpp", '#include "x.hpp"\n')
    assert include.certain


@pytest.mark.parametrize(("above", "late"), [
    ("", False),
    ("// x\n/* int y;\n */\n#pragma once\n#define Z(a) \\\n  a\n\n", False),
    ("struct A;\n", True),
], ids=["nothing", "comments and directives", "code"])
def test_includes_of_marks_an_include_below_code_as_late(above, late):
    """Counts comments and whole macro definitions as no code."""
    (include,) = IncludeResolver(["b/b.hpp"]).includes_of("a/a.hpp", f"{above}#include <b/b.hpp>\n")
    assert include.late is late
