# test_conformance.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests SushiCore against each row, C1 to C23, of the conformance list of project-tools.

A row SushiCore does not carry yet is a strict expected failure whose reason names the gap.
"""

from __future__ import annotations

import datetime
import tomllib
from importlib import resources
from pathlib import Path

import pytest

from sushicore.backlog import BacklogEditor, BacklogStore, check_backlog, next_work
from sushicore.backlog.__main__ import build_command as backlog_command
from sushicore.cmake_driver import CMakeDriver
from sushicore.config_base import ToolConfig
from sushicore.console_memory import RecordingConsole
from sushicore.design import DesignStore
from sushicore.design.__main__ import build_command as design_command
from sushicore.design.check import check_design
from sushicore.files_memory import MemoryFiles
from sushicore.proc_memory import RecordingRunner
from sushicore.testing.labels import K_EVERY_SIZE
from sushicore.tools.check_all import Check, plan_checks, report
from sushicore.tools.checking.check_sushicore_pin import ProjectFile, rule_minimum_is_the_pin
from sushicore.tools.checking.checker import Checker, run
from sushicore.tools.checking.known_findings import Entry, apply_baseline
from sushicore.tools.checking.source_file import SourceFile
from sushicore.tools.ci import check_workflows
from sushicore.tools.commits.check_backlog_trailer import K_ID_PATTERN
from sushicore.tools.documentation import (
    check_changelog,
    check_docs_layout,
    check_docs_truth,
    check_source_comments,
)
from sushicore.tools.documentation.check_module_install import Module as InstallModule
from sushicore.tools.documentation.check_module_install import ModuleSettings, rule_elements
from sushicore.tools.documentation.docs_follow import Change, Follow, page_facts, page_problems
from sushicore.tools.hooks import commit_msg, pre_commit
from sushicore.tools.hooks.install_hooks import hooks_path_command
from sushicore.tools.layering.check_layering import (
    Layout,
    Module,
    ModuleFiles,
    ModuleTree,
    rule_upward_includes,
)
from sushicore.tools.logs import check_logging
from sushicore.tools.testing import check_test_mirror
from sushicore.tools.testing.test_budget import evaluate
from sushicore.tools.testing.timing import Timing

K_ROOT = Path("repo")
K_DAY = datetime.date(2026, 12, 1)
K_PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"
K_CHANGELOG = "docs/reference/CHANGELOG.md"
K_MIRROR = "testing/check_test_mirror.py"
K_UNTESTED = "rule_untested_unit"
K_TOPIC = (
    "# {name}\n\n**Status:** Open\n**Modules:** `modules/sky`\n\n## Problem\n\nP.\n\n"
    "## Decision\n\nD.\n\n## Design\n\nD.\n\n## Phases\n\nNone.\n\n## Open questions\n\nNone.\n"
)
K_TERSE_TOPIC = "# GAMMA\n\n**Status:** Open\n**Modules:** none\n**About:** a note\n"
K_GUIDE = "# Guide\n\n**Describes:** `src/a.py`\n\nText.\n"
K_HELD = "def held():\n    return 1\n"
K_WORKFLOW = (
    "name: ci\non: [push]\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n"
    "      - run: echo built\n"
)
K_C5_GAP = ("C5 gap: `backlog check` fails a malformed entry but not one past its priority's "
            "age limit; late_entries only feeds `backlog check --report`")
K_C6_GAP = ("C6 gap: the commit-msg hook judges the Backlog line but not the subject grammar; "
            "nothing refuses a subject without `type(scope): `")
K_C12_GAP = ("C12 gap: check_changelog checks entry shape and headings but not that "
             "`## Unreleased` opens the changelog")
K_C15_GAP = ("C15 gap: the test command selects small, medium and large by label but sets no "
             "timeout; neither ctest_run nor the CMake helpers give a tier 1 s, 10 s or 120 s")
K_C20_GAP = ("C20 gap: check_workflows only refuses a duplicate key; it does not fail a workflow "
             "that skips the check command or a required platform")


def _write(root: Path, files: dict[str, str]) -> Path:
    """Writes each file below *root* and returns *root*."""
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    return root


def _exit_code(checker: Checker, root: Path, rule: str) -> int:
    """Returns the exit code of one rule of a checker run on *root* from the command line."""
    return run(checker, [str(root), "--rule", rule])


def _memory_backlog(files: MemoryFiles, today: datetime.date = K_DAY) -> BacklogStore:
    """Returns a backlog in memory read on *today*, with the area CORE added when it has none."""
    store = BacklogStore(K_ROOT, lambda: today, files)
    if not store.exists():
        BacklogEditor(store).add_area("CORE")
    return store


def _add(store: BacklogStore, priority: str) -> str:
    """Adds an entry of *priority* to the area CORE and returns its ID."""
    editor = BacklogEditor(store)
    return editor.add_work(area="CORE", priority=priority, title="Do it", done_when="done").ident


def _budget_findings(seconds: tuple[float, float, float]) -> int:
    """Returns how many findings the budget reader gives a small, a medium and a large test."""
    sizes = ("Small", "Medium", "Large")
    timings = [Timing(f"{size}_Suite.case", value) for size, value in zip(sizes, seconds)]
    judged = evaluate(timings, programs={}, exemptions={}, rerun=None, scope="partial", wall=None,
                      factor=1.0, added=None, base="", rebuilt=True, open_backlog=None)
    return len(judged.findings)


def _baseline_code(output: str, open_backlog: frozenset[str] | None) -> int:
    """Returns the exit code the known findings give the test mirror checker for *output*."""
    allowed = [Entry(K_MIRROR, K_UNTESTED, "a.py", 1, "B-1")]
    return apply_baseline(K_MIRROR, 1 if output else 0, output, allowed, K_ID_PATTERN,
                          open_backlog)[0]


@pytest.mark.small
def test_c1_check_command_plans_the_tests_and_exits_one_printing_only_the_failure():
    planned = plan_checks(K_ROOT, K_ROOT / "tools", "py", [], [K_ROOT / "tools" / "tests"])
    checks = [Check("ci/check_workflows.py", (), False), Check("tests", (), True)]
    lines = ["== ci/check_workflows.py\nfinding", "failed: ci/check_workflows.py"]
    assert (planned[-1].name, report(checks, [(1, "finding"), (0, "")])) == ("tests", (lines, 1))


@pytest.mark.small
def test_c2_hooks_point_git_at_the_tracked_folder_and_check_the_staged_index():
    environment = pre_commit.checked_environment(Path("git"), Path("tree"), {})
    assert (hooks_path_command(Path("r"))[-2:], environment["GIT_INDEX_FILE"],
            commit_msg.refusal_lines(["no trailer"])) == (
        ["core.hooksPath", "tools/hooks"], str(Path("git") / "index"),
        ["commit refused: no trailer"])


@pytest.mark.small
def test_c3_backlog_read_offers_its_commands_and_puts_the_higher_priority_first():
    store = _memory_backlog(MemoryFiles())
    _add(store, "P2")
    urgent = _add(store, "P0")
    commands = set(backlog_command(K_ROOT).commands)
    first = next_work(store.entries(), [], K_DAY)[0].ident
    assert ({"list", "show", "next", "here"} <= commands, first) == (True, urgent)


@pytest.mark.small
def test_c4_backlog_write_never_reuses_a_closed_id_and_close_prints_the_changelog_line():
    store = _memory_backlog(MemoryFiles())
    closed = _add(store, "P1")
    line = BacklogEditor(store).close(closed).changelog_line
    added = _add(store, "P1")
    commands = set(backlog_command(K_ROOT).commands)
    assert ({"add", "set", "close"} <= commands, closed in line, added == closed) == (
        True, True, False)


@pytest.mark.small
@pytest.mark.xfail(strict=True, reason=K_C5_GAP)
def test_c5_backlog_check_fails_a_malformed_entry_and_a_late_one():
    broken = _memory_backlog(MemoryFiles())
    broken.files.write_text(broken.area_path("CORE"), "| B-1 | broken |\n")
    files = MemoryFiles()
    _add(_memory_backlog(files), "P0")
    late = _memory_backlog(files, K_DAY + datetime.timedelta(days=30))
    assert (bool(check_backlog(broken)), bool(check_backlog(late))) == (True, True)


@pytest.mark.small
@pytest.mark.xfail(strict=True, reason=K_C6_GAP)
def test_c6_commit_message_check_refuses_a_missing_trailer_and_a_bad_subject():
    known = frozenset({"B-1"})
    missing = commit_msg.commit_problems("fix(core): mend it\n", known, K_ID_PATTERN, None)
    subject = commit_msg.commit_problems("mended it\n\nBacklog: B-1\n", known, K_ID_PATTERN, None)
    assert (bool(missing), bool(subject)) == (True, True)


@pytest.mark.small
def test_c7_design_read_offers_list_show_and_owner():
    assert {"list", "show", "owner"} <= set(design_command(K_ROOT).commands)


@pytest.mark.small
def test_c8_design_check_fails_a_module_two_topics_own_and_a_topic_out_of_format():
    design = K_ROOT / "docs" / "design"
    files = MemoryFiles({
        K_ROOT / "modules" / "sky" / "CMakeLists.txt": "",
        design / "ALPHA" / "README.md": K_TOPIC.format(name="ALPHA"),
        design / "BETA" / "README.md": K_TOPIC.format(name="BETA"),
        design / "GAMMA" / "README.md": K_TERSE_TOPIC,
    })
    store = DesignStore(K_ROOT, lambda: K_DAY, files)
    owned = [finding.path.parent.name for finding in check_design(store, ["module_owner"])]
    shaped = {finding.path.parent.name for finding in check_design(store, ["sections"])}
    assert (owned, shaped) == (["BETA"], {"GAMMA"})


@pytest.mark.medium
def test_c9_docs_layout_fails_a_stray_page_and_an_unreachable_one(tmp_path, capsys):
    root = _write(tmp_path, {"docs/README.md": "# Manual\n", "docs/guides/ORPHAN.md": "# O\n",
                             "docs/notes/STRAY.md": "# Stray\n"})
    assert (_exit_code(check_docs_layout.K_CHECKER, root, "rule_docs_entries"),
            _exit_code(check_docs_layout.K_CHECKER, root, "rule_reachable_from_index")) == (1, 1)


@pytest.mark.medium
def test_c10_docs_truth_fails_a_broken_link_a_missing_path_and_an_absent_name(tmp_path, capsys):
    root = _write(tmp_path, {
        "source/sushi/a.py": K_HELD,
        "docs/README.md": "# Manual\n\n[gone](guides/GONE.md)\n",
        "docs/guides/GUIDE.md": "# Guide\n\n`source/sushi/gone.py`\n\n`vanished_function()`\n",
    })
    assert (_exit_code(check_docs_layout.K_CHECKER, root, "rule_links"),
            _exit_code(check_docs_truth.K_CHECKER, root, "rule_cited_paths"),
            _exit_code(check_docs_truth.K_CHECKER, root, "rule_named_symbols")) == (1, 1, 1)


@pytest.mark.small
def test_c11_docs_follow_fails_a_change_without_its_page_unless_the_message_says_why():
    guide = page_facts("docs/GUIDE.md", K_GUIDE)
    tree = frozenset({"docs/GUIDE.md", "src/a.py"})
    change = (Change("M", "src/a.py"),)
    excuse = "fix: a\n\nDocs: docs/GUIDE.md unchanged (no value named)\n"
    bare = Follow(change, "fix: a\n", (), (guide,), (), tree, tree)
    excused = Follow(change, excuse, (), (guide,), (), tree, tree)
    assert (len(page_problems(bare)), page_problems(excused)) == (1, [])


@pytest.mark.medium
@pytest.mark.xfail(strict=True, reason=K_C12_GAP)
def test_c12_changelog_check_fails_a_shapeless_entry_and_no_unreleased(tmp_path, capsys):
    entry = "- 2026-12-01 — core: Added a thing (`source/a.py`).\n"
    shapeless = _write(tmp_path / "shapeless", {K_CHANGELOG: "## Unreleased\n\n- added it\n"})
    headless = _write(tmp_path / "headless", {K_CHANGELOG: f"## v1.0.0 — 2026-12-01\n\n{entry}"})
    assert (run(check_changelog.K_CHECKER, [str(shapeless)]),
            run(check_changelog.K_CHECKER, [str(headless)])) == (1, 1)


@pytest.mark.medium
def test_c13_source_comments_fail_a_file_without_licence_and_file_block(tmp_path, capsys):
    root = _write(tmp_path, {"source/sushi/bare.py": K_HELD})
    assert (_exit_code(check_source_comments.K_CHECKER, root, "rule_license_block"),
            _exit_code(check_source_comments.K_CHECKER, root, "rule_file_header")) == (1, 1)


@pytest.mark.small
def test_c14_layering_fails_an_include_that_reaches_a_higher_tier():
    geometry = Module("domain", "geometry", K_ROOT / "modules/domain/geometry")
    blas = Module("foundation", "blas", K_ROOT / "modules/foundation/blas")
    mesh = SourceFile(geometry.folder / "include/Project/geometry/mesh.hpp", "")
    backend = SourceFile(blas.folder / "include/Project/blas/backend.hpp",
                         "#include <Project/geometry/mesh.hpp>")
    geometry_names = ("Project", "Project/geometry", "Project/geometry/mesh.hpp")
    blas_names = ("Project", "Project/blas", "Project/blas/backend.hpp")
    tree = ModuleTree(K_ROOT, Layout(("foundation", "domain")), [
        ModuleFiles(geometry, True, geometry_names, (mesh,), (), None),
        ModuleFiles(blas, True, blas_names, (backend,), (), None),
    ], [mesh, backend])
    assert [issue.message for issue in rule_upward_includes(tree)] == [
        "foundation/blas includes up into domain/geometry"]


@pytest.mark.small
@pytest.mark.xfail(strict=True, reason=K_C15_GAP)
def test_c15_test_command_runs_by_tier_with_the_timeout_of_the_tier():
    runner = RecordingRunner(RecordingConsole())
    driver = CMakeDriver(RecordingConsole(), runner)
    driver.ctest_run(ToolConfig(), Path("tree"), None, label_regex="^small$")
    labels = [label.value for label in K_EVERY_SIZE]
    assert (labels, "--timeout" in runner.commands[0].argv) == (["small", "medium", "large"], True)


@pytest.mark.small
def test_c16_test_budget_fails_a_test_just_over_its_tier_budget_and_passes_one_under():
    assert (_budget_findings((0.11, 5.1, 30.1)), _budget_findings((0.09, 4.9, 29.9))) == (3, 0)


@pytest.mark.medium
def test_c17_test_mirror_fails_a_source_file_without_its_test_file(tmp_path, capsys):
    root = _write(tmp_path, {"source/sushi/a.py": K_HELD, "tests/__init__.py": ""})
    assert _exit_code(check_test_mirror.K_CHECKER, root, K_UNTESTED) == 1


@pytest.mark.medium
def test_c18_tolerance_helper_ships_as_package_data():
    header = resources.files("sushicore.tools.testing.support").joinpath("tolerance.hpp")
    project = tomllib.loads(K_PYPROJECT.read_text(encoding="utf-8"))
    shipped = project["tool"]["setuptools"]["package-data"]["sushicore"]
    assert (header.is_file(), "tools/testing/support/*.hpp" in shipped) == (True, True)


@pytest.mark.medium
def test_c19_logging_fails_console_output_written_around_the_logger(tmp_path, capsys):
    root = _write(tmp_path, {"source/sushi/a.py": "def held():\n    print('x')\n"})
    assert _exit_code(check_logging.K_CHECKER, root, "rule_console_output") == 1


@pytest.mark.medium
@pytest.mark.xfail(strict=True, reason=K_C20_GAP)
def test_c20_ci_workflows_fail_a_workflow_that_skips_the_check_command(tmp_path, capsys):
    root = _write(tmp_path, {".github/workflows/ci.yml": K_WORKFLOW})
    assert run(check_workflows.K_CHECKER, [str(root)]) == 1


@pytest.mark.small
def test_c21_tooling_pin_fails_a_recorded_version_that_differs_from_the_install_pin():
    project = ProjectFile(Path("cli/pyproject.toml"), ("sushicore>=0.20.0",), pins=True,
                          minimum="0.19.0")
    assert len(list(rule_minimum_is_the_pin(project))) == 1


@pytest.mark.small
def test_c22_module_install_fails_a_module_without_its_install_elements():
    fragment = "cli/sushistack.deps.toml"
    page = "docs/getting_started/INSTALL.md"
    config = ModuleSettings("sushi-module.toml", fragment, page, (), "")
    module = InstallModule(K_ROOT, config, frozenset({"sushi-module.toml"}), None, ())
    assert [issue.path for issue in rule_elements(module)] == [K_ROOT / fragment, K_ROOT / page]


@pytest.mark.small
def test_c23_known_findings_fail_a_new_finding_a_shrunk_group_and_a_closed_entry():
    finding = f"a.py:1: {K_UNTESTED}: no test file\n"
    grown = finding + f"b.py:1: {K_UNTESTED}: no test file\n"
    assert (_baseline_code(grown, None), _baseline_code("", None),
            _baseline_code(finding, frozenset({"B-2"})), _baseline_code(finding, None)) == (
        1, 1, 1, 0)
