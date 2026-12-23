# test_tree_guard.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A configure is refused when any one rule of a build tree refuses it, and only then."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore import build_admission
from sushicore.cmake_driver_memory import MemoryCMakeDriver
from sushicore.console_memory import RecordingConsole
from sushicore.errors import ConfigError
from sushicore.tree_guard import VariantClaim, refuse_unfit_tree
from sushicore.tree_variants import TreeFeature, TreeVariants

_VARIANTS = TreeVariants((TreeFeature("distributed", "XX_DISTRIBUTED"),))


def _tree_holding(root: Path, *entries: str) -> Path:
    tree = root / "build" / "default-debug"
    tree.mkdir(parents=True)
    (tree / "CMakeCache.txt").write_text("".join(f"{entry}\n" for entry in entries),
                                         encoding="utf-8")
    return tree


def _refuse(tree: Path, source: Path, driver: MemoryCMakeDriver | None = None,
            defines: tuple[str, ...] = (), variant: VariantClaim | None = None) -> None:
    refuse_unfit_tree(driver or MemoryCMakeDriver(RecordingConsole()), tree, build_type="Debug",
                      generator="Ninja", source=source, program="xx", defines=defines,
                      variant=variant)


@pytest.mark.medium
def test_a_tree_that_is_not_there_is_accepted(tmp_path):
    _refuse(tmp_path / "build" / "default-debug", tmp_path)


@pytest.mark.medium
def test_a_tree_of_another_build_type_is_refused(tmp_path):
    tree = _tree_holding(tmp_path, "CMAKE_BUILD_TYPE:STRING=Release")

    with pytest.raises(ConfigError, match="Release tree"):
        _refuse(tree, tmp_path)


@pytest.mark.medium
def test_a_define_of_the_build_type_is_refused(tmp_path):
    with pytest.raises(ConfigError, match="CMAKE_BUILD_TYPE"):
        _refuse(tmp_path / "build" / "default-debug", tmp_path,
                defines=("CMAKE_BUILD_TYPE=Release",))


@pytest.mark.medium
def test_a_tree_holding_a_feature_its_name_does_not_claim_is_refused(tmp_path):
    tree = _tree_holding(tmp_path, "XX_DISTRIBUTED:BOOL=ON")

    with pytest.raises(ConfigError, match="with --distributed"):
        _refuse(tree, tmp_path, variant=VariantClaim(_VARIANTS, (), "xx clean --yes"))


@pytest.mark.medium
def test_a_tree_whose_path_the_caller_chose_keeps_its_features(tmp_path):
    tree = _tree_holding(tmp_path, "XX_DISTRIBUTED:BOOL=ON")

    _refuse(tree, tmp_path)


@pytest.mark.medium
def test_a_stopped_gate_refuses_the_configure(tmp_path):
    tree = tmp_path / "build" / "default-debug"
    stop = build_admission.stop_file(tree)
    stop.parent.mkdir(parents=True)
    stop.write_text("", encoding="utf-8")

    with pytest.raises(build_admission.BuildStoppedError):
        _refuse(tree, tmp_path)


@pytest.mark.medium
def test_a_tree_is_judged_against_the_folder_it_is_configured_from(tmp_path):
    """Checks a consumer tree configured from a subfolder can be configured again."""
    tree = tmp_path / "build" / "default-debug" / "package"
    source = tmp_path / "tests" / "package"
    driver = MemoryCMakeDriver(RecordingConsole()).add_tree(
        tree, generator="Ninja", cache={"CMAKE_HOME_DIRECTORY": str(source)})

    _refuse(tree, source, driver=driver)
    with pytest.raises(ConfigError, match="was configured for"):
        _refuse(tree, tmp_path, driver=driver)
