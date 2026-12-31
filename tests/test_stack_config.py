# test_stack_config.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the toolchain resolution of a module that consumes the shared tree."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from pathlib import Path

from sushicore.devices import DeviceSelection, KernelTargets, TargetArchitecture
from sushicore.provision.sushi_packages.package import Package
from sushicore.provision.sushi_packages.package_set import PackageSet, ResolvedPackage
from sushicore.provision.toolchains.registry import UnknownToolchainError
from sushicore.stack_config import StackConfig


pytestmark = pytest.mark.medium


@dataclass
class _Config(StackConfig):
    """A stack config naming one sibling."""

    sushiruntime_dir: str = ""


def _clang(root):
    """Create a clang++ under *root*'s llvm-sycl bundle and return it."""
    exe = root / "toolchains" / "llvm-sycl" / "bin" / "clang++"
    exe.parent.mkdir(parents=True)
    exe.write_text("")
    return exe


def test_a_stack_config_reads_a_provision_field():
    """Check that a stack config reads a provision field it was given."""
    assert _Config(platform="linux", cxx="/x/clang++").cxx == "/x/clang++"


def test_bundled_clang_is_found_under_the_provision_root(provision_home, tmp_path):
    """Check that bundled clang is found under the provision root."""
    exe = _clang(provision_home)
    assert _Config(platform="linux").bundled_clang(tmp_path) == str(exe)


def test_a_workspace_tree_wins_over_the_provision_root(provision_home, tmp_path):
    """Check that a workspace tree wins over the provision root."""
    workspace = tmp_path / "ws"
    (workspace / ".sushistack").mkdir(parents=True)
    module = workspace / "sushiblas"
    module.mkdir()
    _clang(provision_home)
    exe = _clang(workspace / "dependencies")
    assert _Config(platform="linux").bundled_clang(module) == str(exe)


def test_the_environment_override_is_the_only_root(provision_home, tmp_path, monkeypatch):
    """Check that the environment override is the only root."""
    _clang(provision_home)
    monkeypatch.setenv("SUSHISTACK_DEPS_DIR", str(tmp_path / "empty"))
    assert _Config(platform="linux").bundled_clang(tmp_path) == ""


def test_resolved_vcpkg_finds_the_provision_root_tree(provision_home, tmp_path):
    """Check that resolved vcpkg finds the provision root tree."""
    (provision_home / "vcpkg").mkdir(parents=True)
    assert _Config(platform="linux").resolved_vcpkg(tmp_path) == str(provision_home / "vcpkg")


def test_locate_sibling_returns_the_directory_beside_the_root(tmp_path):
    """Check that locate sibling returns the directory beside the root."""
    root = tmp_path / "sushiblas"
    root.mkdir()
    (tmp_path / "sushiruntime").mkdir()
    found = _Config(platform="linux").locate_sibling(root, "sushiruntime")
    assert found == (tmp_path / "sushiruntime").resolve()


def test_locate_sibling_prefers_the_configured_directory(tmp_path):
    """Check that locate sibling prefers the configured directory."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    cfg = _Config(platform="linux", sushiruntime_dir=str(elsewhere))
    assert cfg.locate_sibling(tmp_path / "sushiblas", "sushiruntime") == elsewhere.resolve()


def test_locate_sibling_is_none_without_a_checkout(tmp_path):
    """Check that locate sibling is none without a checkout."""
    assert _Config(platform="linux").locate_sibling(tmp_path / "x", "sushiruntime") is None


def test_a_linked_workspace_tree_is_searched(provision_home, tmp_path):
    """Check that a linked workspace tree is searched."""
    from sushicore.link_pointer import write_link

    workspace = tmp_path / "ws"
    (workspace / ".sushistack").mkdir(parents=True)
    module = tmp_path / "elsewhere" / "sushiblas"
    (module / "cli").mkdir(parents=True)
    write_link(module / "cli", workspace)
    exe = _clang(workspace / "dependencies")
    assert _Config(platform="linux").bundled_clang(module) == str(exe.resolve())


def test_a_pinned_llvm_root_wins_when_its_compiler_exists(provision_home, tmp_path):
    """Check that a pinned llvm root wins when its compiler exists."""
    _clang(provision_home)
    pinned = tmp_path / "pinned"
    exe = pinned / "bin" / "clang++"
    exe.parent.mkdir(parents=True)
    exe.write_text("")
    cfg = _Config(platform="linux", llvm_root=str(pinned))
    assert cfg.bundled_clang(tmp_path) == str(exe)


def _pin(root, name, version="v1.0.0"):
    """Write *root*'s fragment pinning *name* at *version*."""
    path = root / "cli" / "sushistack.deps.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'[module]\ndepends_on = ["{name}"]\n[sushisystems.{name}]\n'
                    f'version = "{version}"\ncommit = "0123456789abcdef0123456789abcdef01234567"\n', encoding="utf-8")


def test_locate_sibling_finds_the_fetched_copy_of_a_pinned_library(
        tmp_path, provision_home, monkeypatch):
    """Check that a pinned library with no sibling resolves to the copy setup fetched."""
    monkeypatch.delenv("SUSHIRUNTIME_DIR", raising=False)
    root = tmp_path / "sushiblas"
    _pin(root, "sushiruntime")
    fetched = provision_home / "sources" / "sushiruntime" / "v1.0.0"
    fetched.mkdir(parents=True)
    assert _Config(platform="linux").locate_sibling(root, "sushiruntime") == fetched.resolve()


def test_sushi_definitions_hand_cmake_each_resolved_directory(
        tmp_path, provision_home, monkeypatch):
    """Check that each pinned library that resolves becomes -D<NAME>_DIR=<path>."""
    monkeypatch.delenv("SUSHIRUNTIME_DIR", raising=False)
    root = tmp_path / "sushiblas"
    _pin(root, "sushiruntime")
    cfg = _Config(platform="linux")
    assert cfg.sushi_definitions(root) == []

    (tmp_path / "sushiruntime").mkdir()
    sibling = (tmp_path / "sushiruntime").resolve()
    assert cfg.sushi_definitions(root) == [f"-DSUSHIRUNTIME_DIR={sibling}"]


def test_sushi_pins_read_the_fragment_the_module_declares(tmp_path, provision_home):
    """Check that a config naming another fragment path reads its pins from there."""

    @dataclass
    class _Moved(_Config):
        """A config whose fragment sits elsewhere."""

        fragment = "build/deps.toml"

    root = tmp_path / "sushiblas"
    _pin(root, "sushiruntime")
    assert _Moved(platform="linux").sushi_pins(root) == []
    moved = root / "build" / "deps.toml"
    moved.parent.mkdir(parents=True)
    moved.write_text((root / "cli" / "sushistack.deps.toml").read_text(encoding="utf-8"),
                     encoding="utf-8")
    assert [pin.name for pin in _Moved(platform="linux").sushi_pins(root)] == ["sushiruntime"]


def _package_set(left_out=(), packaged=()):
    """Return a real package set naming *packaged* libraries and leaving out *left_out*."""
    resolved = tuple(
        ResolvedPackage(Package(name, "0" * 40, Path("store") / name, {}), None, built=False)
        for name in packaged)
    return PackageSet(resolved, left_out)


def test_sushi_definitions_skip_a_packaged_library(tmp_path, provision_home, monkeypatch):
    """Check that a library in the package set gets no -D<NAME>_DIR."""
    monkeypatch.delenv("SUSHIRUNTIME_DIR", raising=False)
    root = tmp_path / "sushiblas"
    _pin(root, "sushiruntime")
    (tmp_path / "sushiruntime").mkdir()
    packaged = _package_set(packaged=("sushiruntime",))
    assert _Config(platform="linux").sushi_definitions(root, packaged) == []


def test_sushi_definitions_skip_a_library_the_package_set_left_out(
        tmp_path, provision_home, monkeypatch):
    """Check that a library left out of the set gets no -D<NAME>_DIR either."""
    monkeypatch.delenv("SUSHIRUNTIME_DIR", raising=False)
    root = tmp_path / "sushiblas"
    _pin(root, "sushiruntime")
    (tmp_path / "sushiruntime").mkdir()
    left_out = _package_set(left_out=("sushiruntime",))
    assert _Config(platform="linux").sushi_definitions(root, left_out) == []


def test_sushi_packages_hands_the_resolver_the_consumer_request(tmp_path, provision_home):
    """Check the request built from the config: owner, compiler, build type and directories."""
    seen = {}

    class _Resolver:
        """Records the request it resolves."""

        def resolve(self, request):
            """Keep *request* and return a marker."""
            seen["request"] = request
            return "resolved"

    def assemble(keep, report, warn, cmake="cmake"):
        """Record the keep count and the cmake path."""
        seen["keep"], seen["cmake"] = keep, cmake
        return _Resolver()

    root = tmp_path / "sushiai"
    root.mkdir()
    cfg = _Config(platform="linux", cxx="/x/clang++", sushiruntime_dir="/r", package_keep=5,
                  cmake_exe="/c/cmake")
    result = cfg.sushi_packages(root, "release", {"sushiruntime": ("--distributed",)},
                                assemble=assemble)
    request = seen["request"]
    assert result == "resolved"
    assert (request.owner, request.compiler, request.build_type) == ("sushiai", "/x/clang++",
                                                                     "release")
    assert request.configured == {"sushiruntime": "/r"}
    assert request.options == {"sushiruntime": ("--distributed",)}
    assert (seen["keep"], seen["cmake"]) == (5, "/c/cmake")


@pytest.mark.parametrize("asked, named", [(None, "none"), (lambda: "", "")])
def test_sushi_packages_names_the_gpus_of_the_machine_or_those_asked_for(tmp_path, provision_home,
                                                                        asked, named):
    """Check that a build for any machine is not keyed by the cards of this one."""
    seen = []

    class _Resolver:
        """Records what the request says about GPUs."""

        def resolve(self, request):
            """Ask *request* for its GPUs."""
            seen.append(request.gpus())

    root = tmp_path / "sushiai"
    root.mkdir()
    _NoDevice(platform="linux", cxx="c++").sushi_packages(
        root, "release", assemble=lambda *_, **__: _Resolver(), gpus=asked)
    assert seen == [named]


class _NoDevice(_Config):
    """A module on a machine whose devices are all off."""

    def chosen_devices(self, warn=print):
        """Return no device."""
        return DeviceSelection(())


@pytest.mark.parametrize("handed, targets", [
    ("", KernelTargets()), ("nvidia:sm_86", KernelTargets({"nvidia": ("sm_86",)}))])
def test_the_build_above_outranks_the_devices_of_the_machine(handed, targets):
    """Check what a build compiles for on its own and below another."""
    assert _NoDevice(platform="linux", stack_gpus=handed).kernel_targets() == targets


def test_a_gpu_that_no_toolkit_serves_is_named():
    """Check that a card without kernels is not passed over in silence."""

    class _Unserved(_Config):
        """A module on a machine that compiles for a card CUDA has never known."""

        def chosen_devices(self, warn=print):
            """Return the architecture alone."""
            return DeviceSelection((), (TargetArchitecture("amd", "gfxffff"),))

    lines = []
    assert _Unserved(platform="linux").kernel_targets(lines.append).architectures == {}
    assert ["gfxffff" in line for line in lines] == [True]


def test_a_gpu_is_compiled_for_with_the_tools_its_toolchain_brings(tmp_path, monkeypatch):
    """Check that a build on SushiSYCL needs no CUDA toolkit beside the tools setup fetched."""

    class _Card(_Config):
        """A module on a machine that compiles for one NVIDIA architecture."""

        def chosen_devices(self, warn=print):
            """Return the architecture alone."""
            return DeviceSelection((), (TargetArchitecture("nvidia", "sm_86"),))

    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "ptxas").write_bytes(b"")
    monkeypatch.setenv("SY_NVIDIA_TOOLS", str(tmp_path))
    config = _Card(platform="linux", toolchain="sushisycl")
    assert config.kernel_targets() == KernelTargets({"nvidia": ("sm_86",)})


def test_a_config_that_turns_vcpkg_off_resolves_none_whatever_is_present(provision_home, tmp_path):
    """Check that use_vcpkg False resolves no vcpkg, with a tree present and an explicit root set."""
    (provision_home / "vcpkg").mkdir(parents=True)
    config = _Config(platform="linux", use_vcpkg=False, vcpkg_root=str(tmp_path / "v"))
    assert config.resolved_vcpkg(tmp_path) == ""


def test_a_config_that_turns_vcpkg_on_resolves_the_tree(provision_home, tmp_path):
    (provision_home / "vcpkg").mkdir(parents=True)
    config = _Config(platform="windows", use_vcpkg=True)
    assert config.resolved_vcpkg(tmp_path) == str(provision_home / "vcpkg")


def test_a_config_that_never_sets_the_key_keeps_resolving_the_tree(provision_home, tmp_path):
    """A module config without use_vcpkg must not lose the vcpkg it had before the key was read."""
    (provision_home / "vcpkg").mkdir(parents=True)
    config = _Config(platform="windows")
    assert config.use_vcpkg is None
    assert config.resolved_vcpkg(tmp_path) == str(provision_home / "vcpkg")


def test_sibling_dir_returns_the_configured_path(tmp_path):
    """Check that a configured path is returned as given, resolved."""
    configured = tmp_path / "elsewhere"
    assert _Config(platform="linux").sibling_dir(
        tmp_path / "sushiblas", "sushiruntime", str(configured)) == configured.resolve()


def test_sibling_dir_defaults_to_the_name_beside_the_root(tmp_path):
    """Check that without a configured path the directory is ../name beside the root."""
    root = tmp_path / "sushiblas"
    assert _Config(platform="linux").sibling_dir(root, "sushiruntime") == (
        tmp_path / "sushiruntime").resolve()


@pytest.mark.parametrize("settings, expected", [
    ({"stack_cxx": "/above/c++", "cxx": "/pinned/c++"}, "/above/c++"),
    ({"cxx": "/pinned/c++"}, "/pinned/c++"),
    ({"toolchain": "adaptivecpp", "acpp_exe": "/opt/acpp"}, "acpp"),
    ({}, "clang++"),
], ids=["the build above", "the pinned one", "the toolchain's", "the default toolchain's"])
def test_the_compiler_is_the_first_of_four_choices(provision_home, tmp_path, monkeypatch, settings,
                                                   expected):
    """Check the order; a toolchain whose compiler is missing is left to PATH by its name."""
    monkeypatch.setenv("PATH", str(tmp_path))
    assert _Config(platform="linux", **settings).resolved_compiler(tmp_path) == expected


def test_a_toolchain_no_row_has_is_an_error_and_not_the_default(tmp_path):
    """Check that a typing error in the settings does not build with another toolchain."""
    with pytest.raises(UnknownToolchainError, match="dpcpp"):
        _Config(platform="linux", toolchain="dpcpp").sycl_toolchain()


def test_the_choice_handed_to_the_packages_names_the_files_of_the_toolchain(provision_home, tmp_path):
    """Check that a library below finds the install this module found."""
    exe = _clang(provision_home)
    choice = _Config(platform="linux", toolchain="intel-llvm").toolchain_choice(tmp_path)
    assert (choice.name, choice.compiler) == ("intel-llvm", str(exe))
    assert choice.settings == {"llvm_root": str(exe.parent.parent)}
