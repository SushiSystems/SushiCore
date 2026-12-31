# test_check_agent_files.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the agent-file checker: its rules on files in memory, its command line on a repository on disk."""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

from sushicore.tools.checking.checker import run
from sushicore.tools.documentation.check_agent_files import (
    K_CHECKER,
    K_CLAUDE_LIMIT,
    K_MODULE_LIMIT,
    K_ROOT_LIMIT,
    AgentFile,
    AgentFiles,
    advice_crowded,
    advice_former_shape,
    cited_paths,
    rule_claude_repeats,
    rule_code_block,
    rule_size,
    rule_skill_map,
    rule_trap_place,
    rule_trap_reason,
    traps_of,
)
from tests.tools.repo_builder import Repo

K_ROOT = Path("repo")
K_REASON = "<!-- failed: the link broke; cause: a public flag; outcome: gone -->"
K_TRAP = f"- `source/link.cmake`: pass the flags `PRIVATE`. {K_REASON}\n"
K_HEAD = "# Agent instructions\n\nStandard: sushiskills\nPacks: python-code-style\n\n"
K_SKILLS = ("| Task touches | Load |\n| --- | --- |\n| Prose | `humanizer` |\n| Files | `repository-layout` |\n"
            "| C++ | `cpp-code-style`, `logging` |\n| Tests | `testing` |\n")


def files_of(agents: str, claude: str = "@AGENTS.md\n", **fields) -> AgentFiles:
    """Returns the agent files of a repository that is held to the rules."""
    return AgentFiles(K_ROOT, (AgentFile(K_ROOT / "AGENTS.md", agents, K_ROOT_LIMIT, **fields),
                               AgentFile(K_ROOT / "CLAUDE.md", claude, K_CLAUDE_LIMIT)), True)


def messages(rule, found: AgentFiles) -> list[tuple[int, str]]:
    """Returns the line and the message of each issue of a rule."""
    return [(issue.line, issue.message) for issue in rule(found)]


class RuleTest(unittest.TestCase):
    """Runs each rule on a file it must report and on one it must not."""
    K_TEST_SIZE = "small"

    def test_a_file_at_its_limit_passes_and_one_over_it_is_reported(self) -> None:
        self.assertEqual(messages(rule_size, files_of("x\n" * 80)), [])
        self.assertEqual(messages(rule_size, files_of("x\n" * 81)), [(81, "81 lines, the limit is 80")])
        self.assertEqual(messages(rule_size, files_of("x" * 3501)), [(1, "3501 characters, the limit is 3500")])

    def test_a_trap_with_a_place_and_a_reason_passes(self) -> None:
        found = files_of(f"{K_HEAD}## Traps\n\n{K_TRAP}")
        self.assertEqual(messages(rule_trap_place, found) + messages(rule_trap_reason, found), [])

    def test_a_trap_without_a_place_is_reported(self) -> None:
        found = files_of(f"## Traps\n\n- Be careful. {K_REASON}\n")
        self.assertEqual(messages(rule_trap_place, found), [(3, "the trap names no path or symbol in backticks")])

    def test_a_trap_whose_path_is_absent_is_reported(self) -> None:
        found = files_of(f"## Traps\n\n{K_TRAP}", absent=frozenset({"source/link.cmake"}))
        self.assertEqual(messages(rule_trap_place, found),
                         [(3, "the trap names a path that does not exist: source/link.cmake")])

    def test_a_trap_that_lacks_a_field_of_its_reason_is_reported(self) -> None:
        found = files_of("## Traps\n\n- `f`: no. <!-- failed: x; cause: ; outcome: gone -->\n- `g`: no.\n")
        self.assertEqual([line for line, _ in messages(rule_trap_reason, found)], [3, 4])
        self.assertIn("lacks cause;", messages(rule_trap_reason, found)[0][1])

    def test_a_bullet_outside_the_traps_is_no_trap(self) -> None:
        self.assertEqual(traps_of("## Work\n\n- Read the design.\n\n## Traps\n\nNone yet.\n"), [])

    def test_a_pasted_skill_map_is_reported_and_a_table_of_commands_is_not(self) -> None:
        commands = "| Skills say | Here |\n| --- | --- |\n" + "| The checks | `make` |\n" * 5
        self.assertEqual([line for line, _ in messages(rule_skill_map, files_of(f"\n{K_SKILLS}\n{commands}"))], [2])

    def test_a_long_block_of_source_is_reported_and_one_of_commands_is_not(self) -> None:
        text = "```cpp\n" + "x;\n" * 6 + "```\n\n```sh\n" + "make\n" * 9 + "```\n\n```cpp\n" + "x;\n" * 5 + "```\n"
        self.assertEqual([line for line, _ in messages(rule_code_block, files_of(text))], [1])

    def test_a_claude_file_that_repeats_a_section_is_reported(self) -> None:
        found = files_of("## Work\n\nx\n", "@AGENTS.md\n\n## Hooks\n\ny\n\n## Work\n\nx\n")
        self.assertEqual([line for line, _ in messages(rule_claude_repeats, found)], [7])

    def test_a_repository_without_packs_gets_a_note_and_no_finding(self) -> None:
        found = AgentFiles(K_ROOT, files_of("x\n" * 99 + K_SKILLS).files, False)
        self.assertEqual([messages(rule, found) for rule in K_CHECKER.rules.values()], [[]] * len(K_CHECKER.rules))
        self.assertEqual(len(messages(advice_former_shape, found)), 1)

    def test_the_traps_of_a_crowded_file_are_ranked_by_age(self) -> None:
        text = "x\n" * 70 + f"## Traps\n{K_TRAP}{K_TRAP}"
        found = files_of(text, ages=(*(9,) * 71, 5, 3))
        self.assertEqual([(line, message.split("number ")[1][:6]) for line, message in messages(advice_crowded, found)],
                         [(73, "1 of 2"), (72, "2 of 2")])
        self.assertEqual(messages(advice_crowded, files_of(f"## Traps\n{K_TRAP}")), [])

    def test_only_what_reads_as_a_path_is_looked_up(self) -> None:
        self.assertEqual(cited_paths(f"## Traps\n\n{K_TRAP}", ("source",)),
                         {"source/link.cmake": "source/link.cmake"})


class CommandTest(unittest.TestCase):
    """Runs the checker's command line on a repository on disk."""
    K_TEST_SIZE = "medium"

    def test_the_command_reads_the_root_and_the_module_files(self) -> None:
        repo = Repo()
        self.addCleanup(repo.close)
        repo.write("AGENTS.md", f"{K_HEAD}## Traps\n\n{K_TRAP}")
        repo.write("CLAUDE.md", "@AGENTS.md\n")
        repo.write("modules/a/AGENTS.md", "x\n" * (K_MODULE_LIMIT.lines + 1))
        repo.write("third_party/b/AGENTS.md", "x\n" * 500)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = run(K_CHECKER, [str(repo.root)])
        self.assertEqual((code, output.getvalue().splitlines()), (1, [
            "AGENTS.md:8: rule_trap_place: the trap names a path that does not exist: source/link.cmake",
            "modules/a/AGENTS.md:41: rule_size: 41 lines, the limit is 40",
        ]))


if __name__ == "__main__":
    unittest.main()
