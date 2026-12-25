# test_sushi_sycl.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what tells an installed SushiSYCL, and what its package key follows."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.toolchains.building.sushi_sycl import SushiSyclBuilding, package_root
from sushicore.provision.toolchains.toolchain_search import ToolchainSearch

from ..invented_toolchain import memory_search

K_CONFIG = "lib/cmake/SushiSYCL/SushiSYCLConfig.cmake"
K_INSTALLED = {f"/home/toolchains/sushisycl/{K_CONFIG}", "/home/toolchains/sushisycl/bin/sushisycl++"}


def _install(prefix: Path) -> ToolchainSearch:
    """Write a package below *prefix* and return a search whose settings name it."""
    for name in (K_CONFIG, "bin/sushisycl++", "include/sycl/sycl.hpp"):
        path = prefix / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")
    return ToolchainSearch(ProvisionSettings(platform="linux", sushisycl_root=str(prefix)), ())


@pytest.mark.small
def test_a_wrong_setting_does_not_fall_back_to_another_install():
    """Check that a prefix without a package is reported and not replaced."""
    search = memory_search(K_INSTALLED, roots=(Path("/home"),), sushisycl_root="/typo")
    assert package_root(search) is None


@pytest.mark.small
def test_a_tree_names_the_package_it_was_configured_with():
    """Check that a run finds the libraries of its tree with no setting and no install."""
    files = {"/built/dist/" + K_CONFIG}
    cache = {"SushiSYCL_DIR": "/built/dist/lib/cmake/SushiSYCL"}
    search = memory_search(files, cache=cache)
    assert package_root(search) is None
    assert package_root(search.of_tree(Path("/tree"))) == Path("/built/dist")
    pinned = memory_search(files, cache=cache, sushisycl_root="/typo")
    assert package_root(pinned.of_tree(Path("/tree"))) is None
    assert package_root(memory_search(cache=cache).of_tree(Path("/tree"))) is None


@pytest.mark.small
def test_the_package_alone_is_not_an_installed_toolchain():
    """Check that SushiSYCL, which compiles no host code, needs a clang++ beside it."""
    alone = memory_search(K_INSTALLED, roots=(Path("/home"),))
    with_clang = memory_search(K_INSTALLED | {"/llvm/bin/clang++"}, roots=(Path("/home"),),
                               llvm_root="/llvm")
    assert not SushiSyclBuilding().is_installed(alone)
    assert SushiSyclBuilding().is_installed(with_clang)


@pytest.mark.small
def test_the_advice_names_the_setting_and_not_setup():
    """Check that the advice is something that works while no release exists."""
    advice = SushiSyclBuilding().install_advice("sb")
    assert "sushisycl_root" in advice and "setup" not in advice


@pytest.mark.medium
@pytest.mark.parametrize("changed", ["bin/sushisycl++", "include/sycl/sycl.hpp"])
def test_the_identity_follows_the_compiler_and_its_headers(tmp_path, changed):
    """Check that a new SushiSYCL gives another identity, and the same one gives the same."""
    search = _install(tmp_path)
    before = SushiSyclBuilding().identity(search)
    assert before and SushiSyclBuilding().identity(search) == before
    (tmp_path / changed).write_text("another", encoding="utf-8")
    assert SushiSyclBuilding().identity(search) != before


@pytest.mark.small
def test_a_missing_package_has_no_identity():
    """Check that nothing is hashed when there is nothing installed."""
    assert SushiSyclBuilding().identity(memory_search()) == ""
