# test_clean_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The shared `clean` command: which trees a filter selects, and that only --yes removes them."""

import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from sushicore.build_tree import tree_dir
from sushicore.clean_command import (
    CleanExtra, ToolchainTrees, clean_trees, register_clean_command, tree_folders)
from sushicore.console_memory import RecordingConsole
from sushicore.tree_catalog import TreeCatalog, TreeKind
from sushicore.tree_variants import TreeFeature, TreeVariants


pytestmark = pytest.mark.medium

K_NAMES = {None: "default", "address": "asan", "thread": "tsan"}
K_TYPES = ("debug", "release")
K_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class _Driver:
    """Records the trees it was asked to remove, and removes nothing."""

    def __init__(self) -> None:
        self.removed: list[Path] = []

    def clean_tree(self, build_dir: Path) -> None:
        self.removed.append(build_dir)


@dataclass
class _Target:
    """A checkout whose console and driver record."""

    root: Path
    console: RecordingConsole = field(default_factory=RecordingConsole)
    driver: _Driver = field(default_factory=_Driver)


@pytest.fixture
def target(tmp_path: Path) -> _Target:
    """A checkout holding four trees: default-debug, default-release, asan-release, tsan-debug."""
    for name, build_type in (("default", "debug"), ("default", "release"),
                             ("asan", "release"), ("tsan", "debug")):
        tree_dir(tmp_path, name, build_type).mkdir(parents=True)
    return _Target(tmp_path)


def _names(root: Path, trees: list[Path]) -> list[str]:
    """Returns the tree folder names, relative to the build folder."""
    return sorted(tree.relative_to(root / "build").as_posix() for tree in trees)


def test_a_tree_is_found_under_its_name_and_under_its_former_one(target):
    (target.root / "build" / "intel-llvm-debug").mkdir()
    kinds = [TreeKind("debug"), TreeKind("release", "asan"), TreeKind("release", "tsan")]

    trees = tree_folders(target.root, kinds, ("intel-llvm",))

    assert _names(target.root, trees) == ["asan-release", "default-debug", "intel-llvm-debug"]


def test_without_yes_nothing_is_removed_and_the_code_says_so(target):
    code = clean_trees(target, [tree_dir(target.root, "default", "debug")], yes=False)

    assert (code, target.driver.removed) == (2, [])
    assert target.console.texts("error") == ["Nothing was removed. Add --yes to remove them."]


def test_with_yes_every_listed_tree_is_removed(target):
    trees = [tree_dir(target.root, "default", "debug"), tree_dir(target.root, "asan", "release")]

    code = clean_trees(target, trees, yes=True)

    assert (code, target.driver.removed) == (0, trees)


def test_no_tree_is_a_success_that_removes_nothing(tmp_path):
    empty = _Target(tmp_path)

    assert clean_trees(empty, [], yes=False) == 0
    assert empty.console.texts("info") == ["No build tree to remove."]


def _app(target: _Target, names=K_NAMES, type_trees=None, whole_build=False) -> typer.Typer:
    """An application with the shared clean command over *target*."""
    app = typer.Typer(name="sx", add_completion=False)

    @app.command("other")
    def other() -> None:
        """Another command, so `clean` is a command and not the whole application."""

    register_clean_command(
        app, lambda ctx: target, program="sx", panel="Project", names=names, build_types=K_TYPES,
        type_trees=type_trees, whole_build=whole_build)
    return app


def test_the_command_removes_the_selected_tree_with_yes(target):
    result = CliRunner().invoke(_app(target), ["clean", "--type", "debug", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [tree_dir(target.root, "default", "debug")]


def test_the_command_without_yes_exits_two_and_removes_nothing(target):
    result = CliRunner().invoke(_app(target), ["clean"])

    assert result.exit_code == 2
    assert target.driver.removed == []


def test_the_command_refuses_a_build_type_the_cli_does_not_build(target):
    result = CliRunner().invoke(_app(target), ["clean", "--type", "profile", "--yes"])

    assert result.exit_code == 2
    assert target.driver.removed == []


def test_the_command_takes_the_short_type_flag_and_a_sanitizer(target):
    result = CliRunner().invoke(_app(target), ["clean", "-t", "release", "--sanitize", "address", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [tree_dir(target.root, "asan", "release")]


K_ASAN_AS_TYPE = {"asan": "asan-release"}


def test_the_command_removes_the_asan_tree_for_type_asan_and_no_other(target):
    app = _app(target, names={None: "default"}, type_trees=K_ASAN_AS_TYPE)

    result = CliRunner().invoke(app, ["clean", "--type", "asan", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [tree_dir(target.root, "asan", "release")]


def test_the_command_takes_the_short_yes_flag(target):
    result = CliRunner().invoke(_app(target), ["clean", "-t", "debug", "-y"])

    assert result.exit_code == 0
    assert target.driver.removed == [tree_dir(target.root, "default", "debug")]


def test_the_listing_says_what_would_be_removed_and_how_much_each_tree_holds(target):
    (tree_dir(target.root, "default", "debug") / "a.bin").write_bytes(b"x" * 2048)

    clean_trees(target, [tree_dir(target.root, "default", "debug")], yes=False)

    lines = target.console.texts("info")
    assert lines[0] == "These build trees would be removed:"
    assert lines[1].endswith("default-debug  (2.0 KiB)")


def test_the_listing_of_a_removal_says_so(target):
    clean_trees(target, [tree_dir(target.root, "default", "debug")], yes=True)

    assert target.console.texts("info")[0] == "Removing these build trees:"


def test_all_selects_the_whole_build_folder_when_the_cli_offers_it(target):
    app = _app(target, whole_build=True)

    result = CliRunner().invoke(app, ["clean", "--all", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [target.root / "build"]


def test_all_takes_no_type(target):
    app = _app(target, whole_build=True)

    result = CliRunner().invoke(app, ["clean", "--all", "--type", "debug", "--yes"])

    assert result.exit_code == 2
    assert target.driver.removed == []


def test_all_is_refused_by_a_cli_that_does_not_offer_it(target):
    result = CliRunner().invoke(_app(target), ["clean", "--all", "--yes"])

    assert result.exit_code == 2
    assert target.driver.removed == []


def _app_with(target: _Target, **options) -> typer.Typer:
    """An application with the shared clean command and the given optional arguments."""
    app = typer.Typer(name="sx", add_completion=False)

    @app.command("other")
    def other() -> None:
        """Another command, so `clean` is a command and not the whole application."""

    register_clean_command(
        app, lambda ctx: target, program="sx", panel="Project",
        **{"names": K_NAMES, "build_types": K_TYPES, **options})
    return app


def test_a_full_clean_also_removes_the_folders_with_all_names(target):
    package = target.root / "package"
    package.mkdir()
    app = _app_with(target, with_all=lambda found: [found.root / "package"])

    result = CliRunner().invoke(app, ["clean", "--yes"])

    assert result.exit_code == 0
    assert package in target.driver.removed


def test_a_narrowed_clean_leaves_the_folders_with_all_names_alone(target):
    package = target.root / "package"
    package.mkdir()
    app = _app_with(target, with_all=lambda found: [found.root / "package"])

    CliRunner().invoke(app, ["clean", "--type", "debug", "--yes"])

    assert package not in target.driver.removed


def test_the_extra_flag_selects_its_own_folders_instead_of_the_trees(target):
    predictions = target.root / "pred"
    predictions.mkdir()
    extra = CleanExtra("--predictions", "Select the prediction folders.",
                       lambda found: [found.root / "pred"])
    app = _app_with(target, extra=extra)

    result = CliRunner().invoke(app, ["clean", "--predictions", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [predictions]


def test_the_extra_flag_takes_no_type(target):
    extra = CleanExtra("--predictions", "Select the prediction folders.", lambda found: [])
    app = _app_with(target, extra=extra)

    result = CliRunner().invoke(app, ["clean", "--predictions", "--type", "debug", "--yes"])

    assert result.exit_code == 2
    assert target.driver.removed == []


def _named_app(target: _Target) -> typer.Typer:
    """An application whose `--type` names trees: `editor` removes build/editor-*, and no sanitizer."""
    return _app_with(
        target, names={}, build_types=[], whole_build=True,
        named={"editor": lambda root: [root / "build" / "editor-debug", root / "build" / "editor-release"],
               "player": lambda root: [root / "build" / "player-debug"]})


def test_a_named_type_selects_the_folders_its_function_returns(tmp_path):
    for folder in ("editor-debug", "editor-release", "player-debug"):
        (tmp_path / "build" / folder).mkdir(parents=True)
    target = _Target(tmp_path)

    result = CliRunner().invoke(_named_app(target), ["clean", "--type", "editor", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [tmp_path / "build" / "editor-debug",
                                     tmp_path / "build" / "editor-release"]


def test_no_filter_selects_every_named_selection_that_exists(tmp_path):
    for folder in ("editor-debug", "player-debug"):
        (tmp_path / "build" / folder).mkdir(parents=True)
    target = _Target(tmp_path)

    result = CliRunner().invoke(_named_app(target), ["clean", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [tmp_path / "build" / "editor-debug",
                                     tmp_path / "build" / "player-debug"]


class _MemoryDriver(_Driver):
    """A driver that holds trees in memory, as the in-memory CMake driver does, and not on disk."""

    def __init__(self, held) -> None:
        super().__init__()
        self._held = set(held)

    def tree_exists(self, build_dir: Path) -> bool:
        return build_dir in self._held


def test_a_tree_the_driver_holds_is_selected_though_it_is_not_on_disk(tmp_path):
    held = tmp_path / "build" / "default-debug"
    target = _Target(tmp_path, driver=_MemoryDriver({held}))

    result = CliRunner().invoke(_app(target), ["clean", "--type", "debug", "--yes"])

    assert result.exit_code == 0
    assert target.driver.removed == [held]


def test_the_help_example_names_a_type_the_cli_offers(tmp_path):
    result = CliRunner().invoke(_named_app(_Target(tmp_path)), ["clean", "--help"])

    assert "clean --type editor" in K_ANSI.sub("", result.output)


K_VARIANTS = TreeVariants((TreeFeature("distributed", "SX_DISTRIBUTED"),))


@pytest.fixture
def variant_target(target: _Target) -> _Target:
    """The four trees of *target*, and distributed-release and asan-distributed-release."""
    for name in ("distributed", "asan-distributed"):
        tree_dir(target.root, name, "release").mkdir()
    return target


def test_no_filter_selects_the_trees_of_every_feature(variant_target):
    app = _app_with(variant_target, variants=K_VARIANTS)

    result = CliRunner().invoke(app, ["clean", "--yes"])

    assert result.exit_code == 0, result.output
    assert _names(variant_target.root, variant_target.driver.removed) == [
        "asan-distributed-release", "asan-release", "default-debug", "default-release",
        "distributed-release", "tsan-debug"]


@pytest.mark.parametrize(("arguments", "removed"), [
    (["--distributed"], "distributed-release"),
    (["--type", "release"], "default-release"),
    (["--type", "release", "--distributed"], "distributed-release"),
    (["--sanitize", "address", "--distributed"], "asan-distributed-release"),
])
def test_a_feature_flag_moves_the_selection_to_the_trees_built_with_it(
        variant_target, arguments, removed):
    app = _app_with(variant_target, variants=K_VARIANTS)

    result = CliRunner().invoke(app, ["clean", *arguments, "--yes"])

    assert result.exit_code == 0, result.output
    assert variant_target.driver.removed == [variant_target.root / "build" / removed]


def test_a_type_that_names_a_folder_takes_a_feature_flag(variant_target):
    app = _app_with(variant_target, names={None: "default"}, type_trees=K_ASAN_AS_TYPE,
                    variants=K_VARIANTS)

    result = CliRunner().invoke(app, ["clean", "--type", "asan", "--distributed", "--yes"])

    assert result.exit_code == 0, result.output
    assert variant_target.driver.removed == [tree_dir(variant_target.root, "asan-distributed",
                                                      "release")]


def test_all_takes_no_feature_flag(variant_target):
    app = _app_with(variant_target, whole_build=True, variants=K_VARIANTS)

    result = CliRunner().invoke(app, ["clean", "--all", "--distributed", "--yes"])

    assert result.exit_code == 2
    assert variant_target.driver.removed == []


def test_a_feature_word_with_a_hyphen_is_a_flag(target):
    variants = TreeVariants((TreeFeature("sycl-cpu", "SX_SYCL_CPU"),))
    tree_dir(target.root, "sycl-cpu", "release").mkdir()
    app = _app_with(target, variants=variants)

    result = CliRunner().invoke(app, ["clean", "--sycl-cpu", "--yes"])

    assert result.exit_code == 0, result.output
    assert target.driver.removed == [tree_dir(target.root, "sycl-cpu", "release")]


@pytest.fixture
def toolchain_target(target: _Target) -> _Target:
    """The four trees of *target*, and sushisycl-debug, sushisycl-release and asan-sushisycl-release."""
    for name, build_type in (("sushisycl", "debug"), ("sushisycl", "release"),
                             ("asan-sushisycl", "release")):
        tree_dir(target.root, name, build_type).mkdir()
    return target


@pytest.mark.parametrize(("chosen", "arguments", "removed"), [
    ("intel-llvm", ["--type", "debug"], ["default-debug"]),
    ("sushisycl", ["--type", "debug"], ["sushisycl-debug"]),
    ("sushisycl", ["--type", "debug", "--toolchain", "intel-llvm"], ["default-debug"]),
    ("intel-llvm", ["--type", "asan", "--toolchain", "sushisycl"], ["asan-sushisycl-release"]),
    ("intel-llvm", ["--toolchain", "sushisycl"],
     ["asan-sushisycl-release", "sushisycl-debug", "sushisycl-release"]),
    ("sushisycl", [], ["asan-release", "asan-sushisycl-release", "default-debug",
                       "default-release", "sushisycl-debug", "sushisycl-release"]),
])
def test_the_trees_of_a_toolchain_are_selected_as_build_names_them(
        toolchain_target, chosen, arguments, removed):
    """Check that a filter means the chosen toolchain's tree and that no filter means every tree."""
    app = _app_with(toolchain_target, names={None: "default"}, type_trees=K_ASAN_AS_TYPE,
                    toolchains=ToolchainTrees(("intel-llvm", "sushisycl"), lambda _target: chosen))

    result = CliRunner().invoke(app, ["clean", *arguments, "--yes"])

    assert result.exit_code == 0, result.output
    assert _names(toolchain_target.root, toolchain_target.driver.removed) == removed


def test_all_takes_no_toolchain(target):
    app = _app_with(target, whole_build=True,
                    toolchains=ToolchainTrees(("sushisycl",), lambda _target: "sushisycl"))

    result = CliRunner().invoke(app, ["clean", "--all", "--toolchain", "sushisycl", "--yes"])

    assert (result.exit_code, target.driver.removed) == (2, [])


def _named_trees(name: str):
    """Returns the function that gives the two trees of the type *name* below a checkout's build/."""
    return lambda root: [root / "build" / f"{name}-{build_type}" for build_type in K_TYPES]


@pytest.mark.parametrize("chosen, arguments, removed", [
    ("intel-llvm", ["--type", "build"], ["default-debug"]),
    ("sushisycl", ["--type", "build"], ["sushisycl-debug"]),
    ("sushisycl", ["--type", "native"], ["native-sushisycl-debug"]),
    ("intel-llvm", ["--type", "build", "--toolchain", "sushisycl"], ["sushisycl-debug"]),
    ("intel-llvm", [], ["default-debug", "native-debug", "native-sushisycl-debug", "sushisycl-debug"]),
])
def test_a_type_that_names_a_tree_selects_it_as_the_toolchain_names_it(
        tmp_path, chosen, arguments, removed):
    """Check that a CLI whose types name trees finds the ones of each toolchain."""
    for folder in ("default-debug", "native-debug", "sushisycl-debug", "native-sushisycl-debug"):
        (tmp_path / "build" / folder).mkdir(parents=True)
    target = _Target(tmp_path)
    app = _app_with(
        target, names={}, build_types=(),
        named={"build": _named_trees("default"), "native": _named_trees("native")},
        toolchains=ToolchainTrees(("intel-llvm", "sushisycl"), lambda _target: chosen))

    result = CliRunner().invoke(app, ["clean", *arguments, "--yes"])

    assert result.exit_code == 0, result.output
    assert _names(tmp_path, target.driver.removed) == removed


K_CATALOG = TreeCatalog(
    {**TreeCatalog.of_build_types(K_TYPES), "asan": (TreeKind("release", "asan"),)},
    {"thread": "tsan"}, K_VARIANTS)


@pytest.mark.parametrize("arguments, removed", [
    (["--type", "debug"], ["sushisycl-debug"]),
    (["--type", "debug", "--toolchain", "intel-llvm"], ["default-debug", "intel-llvm-debug"]),
    (["--type", "asan"], ["sushisycl-release-asan"]),
    (["--sanitize", "thread", "--toolchain", "intel-llvm"], ["tsan-debug"]),
    (["--distributed"], ["sushisycl-debug-distributed"]),
    ([], ["asan-release", "default-debug", "default-release", "intel-llvm-debug",
          "sushisycl-debug", "sushisycl-debug-distributed", "sushisycl-release-asan",
          "tsan-debug"]),
])
def test_a_filter_selects_the_trees_of_the_catalog(target, arguments, removed):
    """Check a CLI that gives a catalog, on a disk that holds trees of both ways of naming."""
    for folder in ("intel-llvm-debug", "sushisycl-debug", "sushisycl-release-asan",
                   "sushisycl-debug-distributed"):
        (target.root / "build" / folder).mkdir()
    app = _app_with(target, names=None, build_types=(), catalog=K_CATALOG,
                    toolchains=ToolchainTrees(("intel-llvm", "sushisycl"),
                                              lambda _target: "sushisycl"))

    result = CliRunner().invoke(app, ["clean", *arguments, "--yes"])

    assert result.exit_code == 0, result.output
    assert _names(target.root, target.driver.removed) == removed


def test_a_cli_without_toolchains_removes_the_tree_of_any_compiler(target):
    (target.root / "build" / "msvc-debug").mkdir()
    app = _app_with(target, names=None, build_types=(), catalog=K_CATALOG)

    result = CliRunner().invoke(app, ["clean", "--type", "debug", "--yes"])

    assert result.exit_code == 0, result.output
    assert _names(target.root, target.driver.removed) == ["default-debug", "msvc-debug"]
