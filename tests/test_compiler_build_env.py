# test_compiler_build_env.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The environment of a module that needs a compiler and no SYCL toolchain."""

import os
from pathlib import Path

import pytest

from sushicore.compiler_build_env import CompilerBuildEnv, add_compiler_folders
from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.stack_config import StackConfig

pytestmark = pytest.mark.medium

K_CACHE = ".module_env.json"


def _load(compiler: str, build_dir: Path, environment: dict[str, str]) -> dict[str, str]:
    """Returns the environment of a Linux build with *compiler*."""
    return CompilerBuildEnv(console=RecordingConsole(), cache_name=K_CACHE).load(
        StackConfig(platform="linux"), compiler, build_dir, environment)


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


def test_a_compiler_the_path_finds_adds_its_libraries_and_moves_no_folder(tmp_path):
    compiler = _bundle(tmp_path / "llvm")
    path = os.pathsep.join([str(tmp_path / "newer"), str(compiler.parent)])
    built = _load(str(compiler), tmp_path / "build", {"PATH": path})
    assert built == {"PATH": path, "LD_LIBRARY_PATH": str(tmp_path / "llvm" / "lib")}


@pytest.mark.parametrize("compiler", ["/usr/bin/g++", "/usr/local/bin/clang++", "/bin/c++"])
@pytest.mark.parametrize("first_found", [None, "/usr/lib/ccache/g++"])
@pytest.mark.skipif(os.name == "nt", reason="a Windows system has no such folder")
def test_a_compiler_of_the_system_adds_nothing(compiler, first_found):
    """/usr/bin moved before /usr/local/bin, and a release was configured with the older cmake there."""
    env = {"PATH": "/usr/local/bin:/usr/bin"}
    add_compiler_folders(env, compiler, windows=False,
                         which=lambda name, path: name if name == compiler else first_found)
    assert env == {"PATH": "/usr/local/bin:/usr/bin"}


def test_a_compiler_behind_another_of_its_name_comes_first(tmp_path):
    chosen, other = _bundle(tmp_path / "chosen"), _bundle(tmp_path / "other")
    env = {"Path": os.pathsep.join([str(other.parent), str(chosen.parent)])}
    add_compiler_folders(env, str(chosen), windows=True)
    assert env["Path"].split(os.pathsep)[0] == str(chosen.parent) and "LD_LIBRARY_PATH" not in env


@pytest.mark.skipif(os.name != "nt", reason="Windows alone finds a program without its suffix")
def test_a_compiler_written_without_its_suffix_is_the_one_the_path_finds(tmp_path):
    compiler = _bundle(tmp_path / "llvm")
    env = {"Path": os.pathsep.join(["C:/newer", str(compiler.parent)])}
    add_compiler_folders(env, str(compiler.with_suffix("")), windows=True)
    assert env["Path"].startswith("C:/newer")


def test_windows_takes_the_visual_studio_environment_once(tmp_path):
    script = tmp_path / "vcvars64.bat"
    script.write_text("", encoding="utf-8")
    runner = RecordingRunner(RecordingConsole()).script(0, ("INCLUDE=C:/VS/include", "PATH=C:/VS/bin"))
    module = CompilerBuildEnv(console=RecordingConsole(), cache_name=K_CACHE, runner=runner)
    cfg = StackConfig(platform="windows", vs_vcvars=str(script))
    for _ in range(2):
        built = module.load(cfg, "cl", tmp_path / "build", {"Path": "C:/Windows"})
        assert (built["INCLUDE"], built["Path"]) == ("C:/VS/include", "C:/VS/bin" + os.pathsep + "C:/Windows")
    assert len(runner.commands) == 1
