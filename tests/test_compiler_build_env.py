# test_compiler_build_env.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The environment of a module that needs a compiler and no SYCL toolchain."""

import os
from pathlib import Path

import pytest

from sushicore import compiler_build_env
from sushicore.compiler_build_env import CompilerBuildEnv, add_compiler_folders
from sushicore.console_memory import RecordingConsole
from sushicore.stack_config import StackConfig

pytestmark = pytest.mark.medium

K_CACHE = ".module_env.json"


def _load(compiler: str, build_dir: Path, environment: dict[str, str], platform: str = "linux") -> dict[str, str]:
    """Returns the environment of a build with *compiler* on *platform*."""
    cfg = StackConfig(platform=platform, vs_vcvars="C:/VS/vcvars64.bat")
    return CompilerBuildEnv(console=RecordingConsole(), cache_name=K_CACHE).load(
        cfg, compiler, build_dir, environment)


def _bundle(folder: Path) -> Path:
    """Makes a compiler with a library folder beside its own and returns its path."""
    compiler = folder / "bin" / ("clang++.exe" if os.name == "nt" else "clang++")
    compiler.parent.mkdir(parents=True)
    compiler.write_text("", encoding="utf-8")
    compiler.chmod(0o755)
    (folder / "lib").mkdir()
    return compiler


@pytest.mark.parametrize("compiler", ["", "clang++"])
def test_no_compiler_and_a_bare_name_leave_a_copy_of_the_environment(tmp_path, compiler):
    given = {"PATH": "/usr/local/bin", "A": "1"}
    built = _load(compiler, tmp_path / "build", given)
    assert built == given and built is not given


def test_a_compiler_off_the_path_leads_the_search_paths(tmp_path):
    compiler = _bundle(tmp_path / "llvm")
    built = _load(str(compiler), tmp_path / "build", {"PATH": "/usr/bin"})
    assert built["PATH"].split(os.pathsep) == [str(compiler.parent), "/usr/bin"]
    assert built["LD_LIBRARY_PATH"] == str(tmp_path / "llvm" / "lib")


def test_a_compiler_the_path_finds_moves_no_folder(tmp_path):
    """/usr/bin moved before /usr/local/bin, and a release was configured with the older cmake there."""
    compiler = _bundle(tmp_path / "usr")
    given = {"PATH": os.pathsep.join([str(tmp_path / "newer"), str(compiler.parent)])}
    assert _load(str(compiler), tmp_path / "build", given) == given


def test_a_compiler_behind_another_of_its_name_comes_first(tmp_path):
    chosen, other = _bundle(tmp_path / "chosen"), _bundle(tmp_path / "other")
    env = {"Path": os.pathsep.join([str(other.parent), str(chosen.parent)])}
    add_compiler_folders(env, str(chosen), windows=True)
    assert env["Path"].split(os.pathsep)[0] == str(chosen.parent) and "LD_LIBRARY_PATH" not in env


def test_windows_takes_the_visual_studio_environment_once(tmp_path, monkeypatch):
    taken = []

    def snapshot(cfg, console):
        taken.append(cfg.vs_vcvars)
        return {"INCLUDE": "C:/VS/include", "PATH": "C:/VS/bin"}

    monkeypatch.setattr(compiler_build_env, "snapshot_windows", snapshot)
    for _ in range(2):
        built = _load("cl", tmp_path / "build", {"Path": "C:/Windows"}, platform="windows")
        assert (built["INCLUDE"], built["Path"]) == ("C:/VS/include", "C:/VS/bin" + os.pathsep + "C:/Windows")
    assert taken == ["C:/VS/vcvars64.bat"]
