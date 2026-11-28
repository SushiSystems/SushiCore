# test_windows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What the Windows probe plan records in the local config."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.probe_plans import windows as windows_plan
from sushicore.provision.probe_plans.windows import WindowsProbePlan

K_HOME = Path("C:/stub-home")


@pytest.fixture
def offline(monkeypatch):
    """Return a factory of Windows plans that read neither PATH, the disk nor the home's trees."""
    monkeypatch.setattr(windows_plan.home_paths, "found_vcpkg_dir", lambda **_: "")
    monkeypatch.setattr(windows_plan, "discover_installed_toolchains", lambda *_, **__: None)

    def make(glob_hit: str = "", found: Path | None = None, on_path: dict[str, str] | None = None,
             exists: set[str] | None = None, working: set[str] | None = None) -> WindowsProbePlan:
        on_path = on_path or {}
        exists = exists or set()
        working = working or set()
        return WindowsProbePlan(
            first_glob=lambda _patterns: glob_hit, vcvars_finder=lambda: found,
            home=DependencyHome(lambda: K_HOME), which=on_path.get,
            existing=lambda paths: next((path for path in paths if path in exists), ""),
            runs=lambda path: path in working)
    return make


@pytest.mark.small
@pytest.mark.parametrize(("glob_hit", "found", "expected"), [
    ("C:/VS/2022/x.bat", None, "C:/VS/2022/x.bat"),
    ("", Path("/machine/vcvars64.bat"), str(Path("/machine/vcvars64.bat"))),
], ids=["the 2022 glob comes first", "find_vcvars is the fallback"])
def test_the_visual_studio_script_is_looked_for_in_the_glob_then_the_finder(
        offline, glob_hit, found, expected):
    """Check the order in which the Visual Studio script is looked for."""
    values = offline(glob_hit=glob_hit, found=found).resolve_local_config(
        ProvisionSettings(platform="windows"))

    assert values["vs_vcvars"] == expected


@pytest.mark.small
@pytest.mark.parametrize(("glob_hit", "on_path", "working", "expected"), [
    ("C:/oneAPI/icx-cl.exe", {"icx-cl": "C:/path/icx-cl.exe"}, {"C:/oneAPI/icx-cl.exe"},
     ("icx-cl", "C:/oneAPI/icx-cl.exe")),
    ("", {"icx": "C:/path/icx.exe"}, {"C:/path/icx.exe"}, ("icx-cl", "C:/path/icx.exe")),
    ("C:/oneAPI/icx-cl.exe", {}, set(), (None, "")),
], ids=["the install root comes before PATH", "icx on PATH is the fallback",
        "a compiler that does not run is no compiler"])
def test_the_sycl_compiler_is_the_first_one_found_that_runs(offline, glob_hit, on_path, working,
                                                             expected):
    """Check where find_sycl_compiler looks, and that it keeps only a compiler that runs."""
    plan = offline(glob_hit=glob_hit, on_path=on_path, working=working)

    assert plan.find_sycl_compiler(ProvisionSettings(platform="windows")) == expected


@pytest.mark.small
def test_ninja_off_path_is_taken_from_the_tools_folder_of_the_home(offline):
    """Check that ninja falls back to the tools folder of the plan's home."""
    ninja = str(windows_plan.home_paths.tools_dir(home=DependencyHome(lambda: K_HOME)) / "ninja.exe")

    values = offline(exists={ninja}).resolve_local_config(ProvisionSettings(platform="windows"))

    assert values["ninja_exe"] == ninja


@pytest.mark.small
def test_a_tool_on_path_is_recorded_before_any_install_location(offline):
    """Check that cmake on PATH wins over the install locations the plan knows."""
    plan = offline(on_path={"cmake": "C:/path/cmake.exe"},
                   exists={r"C:/Program Files/CMake/bin/cmake.exe"})

    values = plan.resolve_local_config(ProvisionSettings(platform="windows"))

    assert values["cmake_exe"] == "C:/path/cmake.exe"


@pytest.mark.medium
def test_a_configured_visual_studio_script_that_exists_is_kept(tmp_path, offline):
    """Check that a script the config names, and that exists, is recorded without any search."""
    script = tmp_path / "vcvars64.bat"
    script.write_text("", encoding="utf-8")

    values = offline(glob_hit="from glob").resolve_local_config(
        ProvisionSettings(platform="windows", vs_vcvars=str(script)))

    assert values["vs_vcvars"] == str(script)
