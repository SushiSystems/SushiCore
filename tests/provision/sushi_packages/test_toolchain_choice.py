# test_toolchain_choice.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that one choice of a SYCL toolchain reaches every library of a chain and its package key.

The library CLIs are stand-ins: each reads its settings as a module CLI does, from the environment
the build above assembled, and writes the configure argument a module CLI writes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

import pytest

from sushicore.environment_memory import MemoryEnvironment
from sushicore.nested_build import take_choices
from sushicore.provision.sushi_packages.closure_walk import ClosureWalk
from sushicore.provision.sushi_packages.compiler_check import CompilerCheck
from sushicore.provision.sushi_packages.library_cli import LibraryCli
from sushicore.provision.sushi_packages.package_builder import BuildRequest, CliPackageBuilder
from sushicore.provision.sushi_packages.package_environment import PackageEnvironment
from sushicore.provision.sushi_packages.package_request import PackageRequest
from sushicore.provision.sushi_packages.source_locator import SushiSourceLocator
from sushicore.provision.sushi_packages.toolchain_choice import ToolchainChoice
from sushicore.provision.toolchains.registry import ToolchainRegistry
from sushicore.stack_config import StackConfig
from sushicore.toolchain_tree import toolchain_definition
from tests.provision.sushi_packages.package_fakes import Rig, make_key, make_library
from tests.provision.toolchains.invented_toolchain import invented_row

pytestmark = pytest.mark.medium

#: The chain, the library a program links first.
K_CHAIN = ("sushiblas", "sushiruntime", "sushilog")


@dataclass
class _Module(StackConfig):
    """The settings of a stand-in library, whose file names ``first``."""

    registry: ClassVar[ToolchainRegistry] = ToolchainRegistry(
        (invented_row("first", program="/tools/first-c++"),
         invented_row("second", program="/tools/second-c++", identity="ab12")))

    toolchain: str = "first"
    invented_exe: str = ""


@dataclass
class _Chain:
    """Runs the stand-in CLI of each library, which builds the next one below it."""

    root: Path
    lines: dict[str, list[str]] = field(default_factory=dict)

    def build(self, chain: tuple[str, ...], choice: ToolchainChoice, parent: dict[str, str]) -> None:
        """Build the first of *chain* for *choice*, as a CLI whose environment is *parent* does."""
        if not chain:
            return
        name, below = chain[0], chain[1:]

        def run(command: list[str], cwd: Path, env: dict[str, str]) -> int:
            if "build" in command:
                settings = take_choices(_Module(platform="linux"), MemoryEnvironment(env))
                self.lines[name] = [toolchain_definition(settings.toolchain),
                                    settings.resolved_compiler(cwd), settings.invented_exe]
                self.build(below, settings.toolchain_choice(cwd), env)
            return 0

        CliPackageBuilder(run, CompilerCheck(), PackageEnvironment(parent),
                          _Finder()).build(
            BuildRequest(make_key(name), self.root / name, "x", self.root / "prefix" / name,
                         choice.compiler, toolchain=choice))


class _Finder:
    """Finds a CLI in every checkout."""

    def find(self, checkout: Path, name: str) -> LibraryCli:
        """Return the stand-in command."""
        return LibraryCli(name, (name,), checkout / "cli")


@pytest.mark.parametrize("chosen, compiler", [
    ("first", "/tools/first-c++"), ("second", "/tools/second-c++")])
def test_every_library_of_a_chain_is_configured_with_the_toolchain_of_the_first(
        tmp_path, chosen, compiler):
    """Check the configure line of each, whose own settings name one toolchain throughout."""
    chain = _Chain(tmp_path)
    choice = _Module(platform="linux", toolchain=chosen).toolchain_choice(tmp_path)

    chain.build(K_CHAIN, choice, {"PATH": "/bin"})

    expected = [f"-DSUSHI_SYCL_TOOLCHAIN={chosen}", compiler, compiler]
    assert chain.lines == {name: expected for name in K_CHAIN}


@pytest.mark.parametrize("settings", [
    lambda: _Module(platform="linux", toolchain="second"),
    lambda: take_choices(_Module(platform="linux"),
                         MemoryEnvironment({"SUSHISTACK_SYCL_TOOLCHAIN": "second"})),
], ids=["the settings of the module", "the build above"])
def test_a_toolchain_changes_the_key_of_the_libraries_that_compile_sycl(tmp_path, settings):
    """Check the keys by library: one that compiles no SYCL is built once for both toolchains."""
    rig = Rig(tmp_path)
    make_library(rig.workspace, "sushiruntime", ("sushilog",))
    fragment = rig.workspace / "sushiruntime" / "cli" / "sushistack.deps.toml"
    fragment.write_text(fragment.read_text(encoding="utf-8")
                        + '\n[intel-llvm]\nprovides = "sycl-toolchain"\n',
                        encoding="utf-8")

    default = _digests(rig, _Module(platform="linux"))
    other = _digests(rig, settings())

    assert default["sushilog"] == other["sushilog"]
    assert default["sushiruntime"] != other["sushiruntime"]
    assert default["sushiblas"] != other["sushiblas"]


def _digests(rig: Rig, settings: _Module) -> dict[str, str]:
    """Return the digest of the package each library of the rig resolves to under *settings*."""
    choice = settings.toolchain_choice(rig.consumer)
    resolved = rig.resolver.resolve(rig.request(toolchain=choice))
    return {package.name: package.key.digest() for package in resolved.packages}
