# test_check_umbrella.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the rules of tools/layering/check_umbrella.py on trees held in memory, and its command line on a temporary tree."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sushicore.tools.checking.checker import run  # noqa: E402
from sushicore.tools.checking.source_file import SourceFile  # noqa: E402
from sushicore.tools.layering import check_umbrella  # noqa: E402
from sushicore.tools.layering.check_umbrella import (  # noqa: E402
    K_CHECKER,
    UmbrellaLayout,
    UmbrellaTree,
    blank_comments,
    includes_of,
    matches_any,
    public_tail,
    rule_umbrella_excluded,
    rule_umbrella_missing,
    rule_umbrella_nested,
    rule_umbrella_user,
)

K_ROOT = Path("repo")
K_UMBRELLA = "modules/umbrella/include/Lib/lib.hpp"
K_LAYOUT = UmbrellaLayout(
    headers=(K_UMBRELLA,),
    include_names=("Lib/lib.hpp", "Lower/lower.hpp"),
    users=("examples/**/*.cpp", "tests/umbrella/*.cpp"),
    public=("modules/*/*/include/**/*.hpp", "modules/umbrella/include/**/*.hpp"),
    excluded=("modules/**/kernel_launch.hpp",),
)
K_PUBLIC = (
    K_UMBRELLA,
    "modules/core/math/include/Lib/math/vector.hpp",
    "modules/core/math/include/Lib/math/kernel_launch.hpp",
)
K_FILES = {
    K_UMBRELLA: '#include <Lib/math/vector.hpp>\n',
    "modules/core/math/source/vector.cpp": "#include <Lib/math/vector.hpp>\n",
    "examples/demo/main.cpp": "#include <Lib/lib.hpp>\n",
    "tests/umbrella/compile.cpp": '#include "Lib/lib.hpp"\n',
}


def _tree(files: dict[str, str], layout: UmbrellaLayout = K_LAYOUT, public: tuple[str, ...] = K_PUBLIC) -> UmbrellaTree:
    """Returns a tree whose scanned files are every given file and whose umbrellas are the listed ones among them."""
    sources = tuple(SourceFile(K_ROOT / name, text) for name, text in sorted(files.items()))
    umbrellas = tuple(source for source in sources if source.path.relative_to(K_ROOT).as_posix() in layout.headers)
    return UmbrellaTree(K_ROOT, layout, sources, umbrellas, public)


def _found(rule, tree: UmbrellaTree) -> list[tuple[str, int]]:
    """Returns the root-relative path and line of each issue a rule yields."""
    return [(issue.path.relative_to(K_ROOT).as_posix(), issue.line) for issue in rule(tree)]


class IncludeScanTest(unittest.TestCase):
    """Reads include directives outside comments."""
    K_TEST_SIZE = "small"

    def test_both_spellings_are_read_with_their_line(self) -> None:
        source = SourceFile(K_ROOT / "a.cpp", '#include <A/a.hpp>\n#  include "B/b.hpp"\nint x;\n')
        self.assertEqual([(i.target, i.line) for i in includes_of(source)], [("A/a.hpp", 1), ("B/b.hpp", 2)])

    def test_comments_hide_an_include(self) -> None:
        text = "// #include <A/a.hpp>\n/* #include <B/b.hpp>\n#include <C/c.hpp> */\n#include <D/d.hpp> // x\n"
        self.assertEqual([(i.target, i.line) for i in includes_of(SourceFile(K_ROOT / "a.cpp", text))],
                         [("D/d.hpp", 4)])

    def test_a_block_opener_in_a_line_comment_starts_no_block(self) -> None:
        text = "// see /* here\n#include <A/a.hpp>\n"
        self.assertEqual([i.target for i in includes_of(SourceFile(K_ROOT / "a.cpp", text))], ["A/a.hpp"])

    def test_blanking_keeps_the_line_count(self) -> None:
        self.assertEqual(blank_comments("a /* x\ny */ b").count("\n"), 1)


class GlobTest(unittest.TestCase):
    """Matches root-relative paths against the globs the settings hold."""
    K_TEST_SIZE = "small"

    def test_double_star_spans_folders_and_single_star_does_not(self) -> None:
        self.assertTrue(matches_any(["modules/**/*.hpp"], "modules/a/b/include/x.hpp"))
        self.assertTrue(matches_any(["modules/**/*.hpp"], "modules/x.hpp"))
        self.assertFalse(matches_any(["modules/*/*.hpp"], "modules/a/b/x.hpp"))

    def test_tail_is_the_part_after_the_first_include_folder(self) -> None:
        self.assertEqual(public_tail("modules/a/b/include/Lib/b/x.hpp"), "Lib/b/x.hpp")
        self.assertEqual(public_tail("modules/a/x.hpp"), "modules/a/x.hpp")


class RuleUmbrellaUserTest(unittest.TestCase):
    """Reports a scanned file that includes an umbrella without being a user."""
    K_TEST_SIZE = "small"

    def test_a_tree_that_keeps_the_rule_is_clean(self) -> None:
        self.assertEqual(_found(rule_umbrella_user, _tree(K_FILES)), [])

    def test_a_module_source_and_a_test_are_reported_for_own_and_lower_names(self) -> None:
        files = {
            **K_FILES,
            "modules/core/math/source/vector.cpp": "#include <Lower/lower.hpp>\n",
            "tests/core/math/test_vector.cpp": '#include "Lib/lib.hpp"\n',
            "modules/core/math/include/Lib/math/vector.hpp": "// #include <Lib/lib.hpp>\n#include <Lib/lib.hpp>\n",
        }
        self.assertEqual(_found(rule_umbrella_user, _tree(files)), [
            ("modules/core/math/include/Lib/math/vector.hpp", 2),
            ("modules/core/math/source/vector.cpp", 1),
            ("tests/core/math/test_vector.cpp", 1),
        ])

    def test_an_umbrella_is_left_to_the_nested_rule(self) -> None:
        files = {**K_FILES, K_UMBRELLA: "#include <Lower/lower.hpp>\n"}
        self.assertEqual(_found(rule_umbrella_user, _tree(files)), [])


class RuleUmbrellaExcludedTest(unittest.TestCase):
    """Reports an umbrella that includes an excluded header."""
    K_TEST_SIZE = "small"

    def test_an_excluded_include_is_reported_with_its_line(self) -> None:
        files = {**K_FILES, K_UMBRELLA: "#include <Lib/math/vector.hpp>\n#include <Lib/math/kernel_launch.hpp>\n"}
        self.assertEqual(_found(rule_umbrella_excluded, _tree(files)), [(K_UMBRELLA, 2)])

    def test_an_umbrella_of_declarations_is_clean(self) -> None:
        self.assertEqual(_found(rule_umbrella_excluded, _tree(K_FILES)), [])


class RuleUmbrellaNestedTest(unittest.TestCase):
    """Reports an umbrella that includes another umbrella."""
    K_TEST_SIZE = "small"

    def test_an_include_of_a_listed_name_is_reported(self) -> None:
        files = {**K_FILES, K_UMBRELLA: "#include <Lower/lower.hpp>\n"}
        self.assertEqual(_found(rule_umbrella_nested, _tree(files)), [(K_UMBRELLA, 1)])

    def test_an_ordinary_include_is_clean(self) -> None:
        self.assertEqual(_found(rule_umbrella_nested, _tree(K_FILES)), [])


class RuleUmbrellaMissingTest(unittest.TestCase):
    """Reports a public header no umbrella includes."""
    K_TEST_SIZE = "small"

    def test_a_complete_umbrella_is_clean(self) -> None:
        self.assertEqual(_found(rule_umbrella_missing, _tree(K_FILES)), [])

    def test_a_header_no_umbrella_includes_is_reported_but_an_excluded_one_is_not(self) -> None:
        public = (*K_PUBLIC, "modules/core/io/include/Lib/io/file.hpp")
        self.assertEqual(_found(rule_umbrella_missing, _tree(K_FILES, public=public)),
                         [("modules/core/io/include/Lib/io/file.hpp", 1)])

    def test_a_header_one_of_two_umbrellas_includes_is_present(self) -> None:
        second = "modules/umbrella/include/Lib/extra.hpp"
        layout = UmbrellaLayout(headers=(K_UMBRELLA, second), public=K_LAYOUT.public, excluded=K_LAYOUT.excluded)
        files = {**K_FILES, K_UMBRELLA: "", second: "#include <Lib/math/vector.hpp>\n"}
        self.assertEqual(_found(rule_umbrella_missing, _tree(files, layout, (*K_PUBLIC, second))), [])


class ShellTest(unittest.TestCase):
    """Runs the command line on a tree on disk, so the files the shell reads reach the rules."""
    K_TEST_SIZE = "medium"

    def _write(self, root: Path, files: dict[str, str]) -> None:
        """Writes the files below the root."""
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def _run(self, root: Path, layout: UmbrellaLayout) -> tuple[int, list[str]]:
        """Runs the checker on a root with a layout and returns its exit code and printed lines."""
        output = io.StringIO()
        with mock.patch.object(check_umbrella, "K_LAYOUT", layout), contextlib.redirect_stdout(output):
            code = run(K_CHECKER, [str(root)])
        return code, output.getvalue().splitlines()

    def test_cli_reports_one_finding_per_breach_of_each_rule(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            files = {
                **K_FILES,
                K_UMBRELLA: "#include <Lib/math/kernel_launch.hpp>\n#include <Lower/lower.hpp>\n",
                "modules/core/math/include/Lib/math/vector.hpp": "",
                "modules/core/math/include/Lib/math/kernel_launch.hpp": "",
                "modules/core/math/source/vector.cpp": "#include <Lib/lib.hpp>\n",
            }
            self._write(Path(folder), files)
            code, lines = self._run(Path(folder), K_LAYOUT)
        self.assertEqual(code, 1)
        self.assertEqual(lines, [
            "modules/core/math/include/Lib/math/vector.hpp:1: rule_umbrella_missing: no umbrella includes Lib/math/vector.hpp",
            "modules/core/math/source/vector.cpp:1: rule_umbrella_user: includes the umbrella Lib/lib.hpp; "
            "only a listed umbrella user may",
            "modules/umbrella/include/Lib/lib.hpp:1: rule_umbrella_excluded: the umbrella includes "
            "Lib/math/kernel_launch.hpp, an excluded header",
            "modules/umbrella/include/Lib/lib.hpp:2: rule_umbrella_nested: the umbrella includes the umbrella "
            "Lower/lower.hpp",
        ])

    def test_cli_exits_zero_on_a_tree_that_keeps_the_rules(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self._write(Path(folder), {
                **K_FILES,
                "modules/core/math/include/Lib/math/vector.hpp": "",
                "modules/core/math/include/Lib/math/kernel_launch.hpp": "",
            })
            self.assertEqual(self._run(Path(folder), K_LAYOUT), (0, []))

    def test_cli_does_nothing_for_a_repository_that_lists_no_umbrella(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self._write(Path(folder), {"modules/core/math/source/vector.cpp": "#include <Lib/lib.hpp>\n"})
            self.assertEqual(self._run(Path(folder), UmbrellaLayout(include_names=("Lib/lib.hpp",))), (0, []))


if __name__ == "__main__":
    unittest.main()
