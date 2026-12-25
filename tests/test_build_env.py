# test_build_env.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Keeping a debugging session's device choice out of the cached build environment."""

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from sushicore.build_env import (CALLER_TEMP_VARS, RUNTIME_DEVICE_VARS, StackBuildEnv, merge_env,
                                 parse_windows_set, prepend_path, read_cache, snapshot_script,
                                 snapshot_vcvars, snapshot_windows, without_caller_choices,
                                 without_device_selection, write_cache)
from sushicore.config_base import ToolConfig
from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.profile import ModuleProfile
from sushicore.provision.toolchains.sycl_toolchain import EnvironmentScript
from sushicore.stack_config import StackConfig


@dataclass
class _SiblingConfig(StackConfig):
    """A stack config with one sibling checkout, as a module that builds a dependency in-tree has."""

    core_dir: str = ""


K_CONFIG = _SiblingConfig(platform="windows", vs_vcvars="C:/VS/vcvars64.bat", core_dir="D:/core")


def _runner(code, stdout):
    """Return a runner that answers the snapshot command with *code* and the lines of *stdout*."""
    return RecordingRunner(RecordingConsole()).script(code, tuple(stdout.splitlines()))


class _Script(RecordingRunner):
    """Answers the snapshot command with a text that holds NUL characters."""

    def __init__(self, console, code: int, output: str) -> None:
        """Script the exit code and the output."""
        super().__init__(console)
        self._answer = (code, output, "")
        self.asked: list[list[str]] = []

    def capture(self, cmd, cwd=None, env=None, timeout=None):
        """Record the command and return the scripted answer."""
        self.asked.append(list(cmd))
        return self._answer


@pytest.mark.small
def test_without_device_selection_drops_every_listed_variable():
    env = {name: "whatever" for name in RUNTIME_DEVICE_VARS}
    assert without_device_selection(env) == {}


@pytest.mark.small
def test_without_device_selection_keeps_the_toolchain_entries():
    env = {"PATH": "C:/msvc/bin", "INCLUDE": "C:/sdk", "ONEAPI_DEVICE_SELECTOR": "opencl:cpu"}
    assert without_device_selection(env) == {"PATH": "C:/msvc/bin", "INCLUDE": "C:/sdk"}


@pytest.mark.small
def test_without_device_selection_ignores_case():
    assert without_device_selection({"oneapi_device_selector": "opencl:cpu"}) == {}


@pytest.mark.small
def test_a_dumped_shell_environment_loses_only_the_device_choice():
    dumped = parse_windows_set("PATH=C:/msvc/bin\nONEAPI_DEVICE_SELECTOR=opencl:cpu\n")
    assert dumped["ONEAPI_DEVICE_SELECTOR"] == "opencl:cpu"
    assert without_device_selection(dumped) == {"PATH": "C:/msvc/bin"}


@pytest.mark.small
def test_without_caller_choices_drops_the_scratch_folder():
    env = {name: "C:/Users/me/AppData/Local/Temp" for name in CALLER_TEMP_VARS}
    env["PATH"] = "C:/msvc/bin"
    assert without_caller_choices(env) == {"PATH": "C:/msvc/bin"}


@pytest.mark.small
def test_without_caller_choices_drops_the_device_choice():
    env = {"PATH": "C:/msvc/bin", "ONEAPI_DEVICE_SELECTOR": "opencl:cpu"}
    assert without_caller_choices(env) == {"PATH": "C:/msvc/bin"}


@pytest.mark.small
def test_a_callers_scratch_folder_survives_a_cached_snapshot():
    # A snapshot's TMP must not send every compile's temporaries to the drive it was taken on.
    cached = without_caller_choices({"PATH": "C:/msvc/bin", "TMP": "C:/Temp"})
    assert merge_env({"TMP": "D:/build/tmp"}, cached)["TMP"] == "D:/build/tmp"


@pytest.mark.small
def test_a_cache_written_before_this_existed_heals_on_read():
    # A stale cache must not pin the device for later runs; see docs/architecture/OVERVIEW.md.
    cached = without_caller_choices({"PATH": "C:/msvc/bin", "ONEAPI_DEVICE_SELECTOR": "opencl:cpu"})
    merged = merge_env({"PATH": "C:/system"}, cached)
    assert "ONEAPI_DEVICE_SELECTOR" not in merged


@pytest.mark.medium
def test_a_cache_still_round_trips_what_the_build_needs(tmp_path):
    cache_file = tmp_path / ".sushi_env.json"
    write_cache(cache_file, "k", {"PATH": "C:/msvc/bin", "LIB": "C:/msvc/lib"})
    assert read_cache(cache_file, "k") == {"PATH": "C:/msvc/bin", "LIB": "C:/msvc/lib"}


@pytest.mark.small
def test_a_callers_device_choice_survives_the_merge_with_a_cached_snapshot():
    # A caller's own export still reaches the run; see docs/architecture/OVERVIEW.md, build_env.
    merged = merge_env({"ONEAPI_DEVICE_SELECTOR": "cuda:gpu", "PATH": "C:/system"},
                       {"PATH": "C:/msvc/bin"})
    assert merged["ONEAPI_DEVICE_SELECTOR"] == "cuda:gpu"


@pytest.mark.small
def test_snapshot_vcvars_names_the_path_and_drops_device_selection():
    runner = _runner(0, "PATH=C:/msvc\nCUDA_VISIBLE_DEVICES=0\n")
    console = RecordingConsole()
    vcvars = Path("C:/VS/vcvars64.bat")
    assert snapshot_vcvars(vcvars, console, runner) == {"PATH": "C:/msvc"}
    assert [c.argv for c in runner.commands] == [(f'cmd /c call "{vcvars}" >nul && set',)]
    assert console.texts("info") == [f"Loading Visual Studio environment from {vcvars}"]


@pytest.mark.small
def test_snapshot_vcvars_warns_and_returns_none_on_failure():
    console = RecordingConsole()
    assert snapshot_vcvars(Path("C:/VS/vcvars64.bat"), console, _runner(1, "")) is None
    assert console.texts("warn") == ["vcvars64.bat returned non-zero; using the current env."]


@pytest.mark.medium
def test_snapshot_windows_keeps_its_own_command_and_messages(tmp_path):
    vcvars = tmp_path / "vcvars64.bat"
    vcvars.write_text("")
    runner = _runner(0, "PATH=C:/msvc\n")
    console = RecordingConsole()
    cfg = ToolConfig(vs_vcvars=str(vcvars))
    assert snapshot_windows(cfg, console, runner) == {"PATH": "C:/msvc"}
    assert [c.argv for c in runner.commands] == [('cmd /c call "' + str(vcvars) + '" && set',)]
    assert console.texts("info") == ["Loading Visual Studio environment (vcvars64)..."]


@pytest.mark.medium
def test_a_cache_that_cannot_be_written_is_recorded(tmp_path, caplog):
    """Check that write_cache logs one warning naming the file it could not write."""
    cache_file = tmp_path / "taken"
    cache_file.mkdir()
    with caplog.at_level("WARNING", logger="sushicore.build_env"):
        write_cache(cache_file, "k", {"PATH": "C:/msvc/bin"})
    warnings = [r for r in caplog.records if r.name == "sushicore.build_env"]
    assert [r.levelname for r in warnings] == ["WARNING"]
    assert str(cache_file) in warnings[0].getMessage()


@pytest.mark.small
def test_prepend_path_puts_the_directories_first_in_a_case_insensitive_variable():
    env = {"Path": "C:/old"}
    prepend_path(env, "PATH", ["C:/a", "C:/b"])
    assert env == {"Path": os.pathsep.join(["C:/a", "C:/b", "C:/old"])}


@pytest.mark.small
@pytest.mark.parametrize("changed", [
    {"platform": "linux"},
    {"vs_vcvars": "C:/VS2/vcvars64.bat"},
    {"core_dir": "D:/elsewhere"},
    {"toolchain": "sushisycl"},
])
def test_the_cache_key_changes_with_what_the_environment_is_made_of(changed):
    build_env = StackBuildEnv(profile=ModuleProfile("SushiTest", "st", "ST", siblings=("core",)),
                              console=None, find_root=Path.cwd)
    assert build_env.cache_key(replace(K_CONFIG, **changed)) != build_env.cache_key(K_CONFIG)


@pytest.mark.small
def test_the_cache_key_does_not_change_with_an_unrelated_setting():
    build_env = StackBuildEnv(profile=ModuleProfile("SushiTest", "st", "ST", siblings=("core",)),
                              console=None, find_root=Path.cwd)
    assert build_env.cache_key(replace(K_CONFIG, cxx="clang++")) == build_env.cache_key(K_CONFIG)


@pytest.mark.medium
def test_the_cache_key_changes_with_the_script_of_the_toolchain(tmp_path):
    """Check that naming another oneAPI is not answered with the environment of the first."""
    build_env = StackBuildEnv(profile=ModuleProfile("SushiTest", "st", "ST"), console=None,
                              find_root=lambda: tmp_path)
    roots = [tmp_path / "oneapi-2025", tmp_path / "oneapi-2026"]
    for root in roots:
        root.mkdir()
        (root / "setvars.sh").write_text("", encoding="utf-8")
    keys = {build_env.cache_key(_SiblingConfig(platform="linux", toolchain="oneapi",
                                               oneapi_root=str(root)))
            for root in roots}
    assert len(keys) == 2


@pytest.mark.medium
def test_the_script_of_a_toolchain_is_sourced_by_bash(tmp_path):
    """Check the command, that a value of several lines survives, and what the caller keeps."""
    path = tmp_path / "setvars.sh"
    path.write_text("", encoding="utf-8")
    console = RecordingConsole()
    output = "PATH=/oneapi/bin\0NOTE=first\nsecond\0ONEAPI_DEVICE_SELECTOR=cuda:gpu\0"
    runner = _Script(console, 0, output)
    found = snapshot_script(EnvironmentScript(path, ("--force",)), console, runner)
    assert found == {"PATH": "/oneapi/bin", "NOTE": "first\nsecond"}
    assert runner.asked == [["bash", "-c", f'source "{path}" --force >/dev/null 2>&1; env -0']]


@pytest.mark.medium
def test_a_script_that_fails_or_is_missing_leaves_the_environment(tmp_path):
    """Check that both give None, and that only the failure is reported."""
    path = tmp_path / "setvars.sh"
    console = RecordingConsole()
    assert snapshot_script(EnvironmentScript(path), console, _Script(console, 0, "A=b")) is None
    assert snapshot_script(None, console, _Script(console, 0, "A=b")) is None
    assert console.calls == []
    path.write_text("", encoding="utf-8")
    assert snapshot_script(EnvironmentScript(path), console, _Script(console, 1, "")) is None
    assert console.texts("warn") == ["setvars.sh returned non-zero; using current env."]


@pytest.mark.medium
@pytest.mark.parametrize("platform, library_path", [("linux", "/old"), ("windows", None)])
def test_the_folders_of_the_chosen_toolchain_lead_the_search_paths(tmp_path, platform, library_path):
    """Check that the bundle's programs lead PATH, and its libraries the path of Linux alone."""
    for name in ("bin", "lib"):
        (tmp_path / name).mkdir()
    for name in ("clang++", "clang++.exe"):
        (tmp_path / "bin" / name).write_text("", encoding="utf-8")
    cfg = _SiblingConfig(platform=platform, llvm_root=str(tmp_path), use_vcpkg=False)
    environment = {"PATH": "/usr/bin", "LD_LIBRARY_PATH": "/old"}
    StackBuildEnv(profile=ModuleProfile("SushiTest", "st", "ST"), console=None,
                  find_root=lambda: tmp_path).inject_toolchain(cfg, environment)
    assert environment["PATH"].split(os.pathsep) == [str(tmp_path / "bin"), "/usr/bin"]
    leading = [] if library_path is None else [str(tmp_path / "lib")]
    assert environment["LD_LIBRARY_PATH"].split(os.pathsep) == [*leading, "/old"]


@pytest.mark.medium
def test_a_tree_brings_the_folder_of_the_toolchain_it_was_configured_with(tmp_path):
    """Check that a run finds SushiSYCL's libraries from the tree when no setting names them."""
    package = tmp_path / "dist" / "lib" / "cmake" / "SushiSYCL"
    package.mkdir(parents=True)
    (tmp_path / "dist" / "bin").mkdir()
    (package / "SushiSYCLConfig.cmake").write_text("", encoding="utf-8")
    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "CMakeCache.txt").write_text(f"SushiSYCL_DIR:PATH={package.as_posix()}\n", encoding="utf-8")
    cfg = _SiblingConfig(platform="windows", toolchain="sushisycl", use_vcpkg=False)
    environment = {"PATH": "first"}
    StackBuildEnv(profile=ModuleProfile("SushiTest", "st", "ST"), console=None,
                  find_root=lambda: tmp_path).inject_toolchain(cfg, environment, tree)
    assert environment["PATH"].split(os.pathsep) == [str(tmp_path / "dist" / "bin"), "first"]
