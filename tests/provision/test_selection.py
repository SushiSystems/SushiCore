# test_selection.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the toolchain selection rule."""

from __future__ import annotations

import pytest

from sushicore.provision.fragments import Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.selection import components, derive, enabled_keys, selection_of
from sushicore.provision.toolchains.registry import DEFAULT_REGISTRY


pytestmark = pytest.mark.small


def _sycl(name: str) -> Dependency:
    """Return a toolchain dependency providing the SYCL capability."""
    return Dependency(name=name, provides="sycl-toolchain", owner="sushiruntime")


_RUNTIME = InMemoryDependencySource([_sycl("intel-llvm"), _sycl("adaptivecpp"), _sycl("oneapi")])


def _keys(source, present=None, **options) -> list[str]:
    """Return the keys a run over *source* turns on."""
    return enabled_keys(derive(source, present=present or {}, **options))


def test_an_unsatisfied_group_turns_on_its_first_declared_member():
    """Check that an unsatisfied group turns on its first declared member."""
    assert _keys(_RUNTIME) == ["intel-llvm"]


def test_declaration_order_decides_the_default():
    """Check that declaration order decides the default."""
    source = InMemoryDependencySource([_sycl("adaptivecpp"), _sycl("intel-llvm")])
    assert _keys(source) == ["adaptivecpp"]


def test_the_chosen_toolchain_is_installed_before_the_first_declared_one():
    """Check that setup installs the toolchain the settings name."""
    assert _keys(_RUNTIME, chosen="adaptivecpp") == ["adaptivecpp"]


def test_a_chosen_toolchain_no_module_declares_is_not_installed():
    """Check that a choice outside the group leaves the group its first member."""
    source = InMemoryDependencySource([_sycl("intel-llvm")])
    assert _keys(source, chosen="oneapi") == ["intel-llvm"]


def test_a_satisfied_group_turns_nothing_on():
    """Check that a satisfied group turns nothing on."""
    assert _keys(_RUNTIME, {"oneapi": True}) == []


def test_another_toolchain_does_not_stand_in_for_the_chosen_one():
    """Check that a build is never left without the toolchain its settings name."""
    assert _keys(_RUNTIME, {"oneapi": True}, chosen="intel-llvm") == ["intel-llvm"]


def test_a_present_choice_is_installed_again_only_when_it_renews_itself():
    """Check that a raised pin reaches SushiSYCL and that no bundle is downloaded twice."""
    source = InMemoryDependencySource([_sycl("intel-llvm"), _sycl("sushisycl")])
    present = {"intel-llvm": True, "sushisycl": True}
    assert _keys(source, present, chosen="intel-llvm") == []
    assert _keys(source, present, chosen="sushisycl") == ["sushisycl"]


@pytest.mark.parametrize(("chosen", "requested", "own_tools", "adapters", "opencl"), [
    ("sushisycl", (), {"nvidia"}, False, False),
    ("sushisycl", ("intel-llvm",), set(), True, True),
    ("intel-llvm", (), set(), True, True),
    ("oneapi", (), set(), False, True),
], ids=["its own tools", "beside one that needs CUDA", "a present default", "no adapters"])
def test_the_gpu_toolkits_follow_the_toolchains_in_use(
        chosen, requested, own_tools, adapters, opencl):
    """Check what a run leaves out beside the toolchains, the present choice counted."""
    source = InMemoryDependencySource([_sycl("sushisycl"), _sycl("intel-llvm"), _sycl("oneapi")])
    selection = derive(source, {chosen: True}, requested=requested, chosen=chosen)
    assert (selection.own_tools, selection.adapters, selection.opencl_processor) == (
        frozenset(own_tools), adapters, opencl)


def test_a_requested_key_turns_on_beside_the_default():
    """Check that a requested key turns on beside the default."""
    assert _keys(_RUNTIME, requested=["adaptivecpp"]) == ["intel-llvm", "adaptivecpp"]


def test_a_requested_key_turns_on_in_a_satisfied_group():
    """Check that a requested key turns on in a satisfied group."""
    assert _keys(_RUNTIME, {"intel-llvm": True}, requested=["oneapi"]) == ["oneapi"]


def test_an_unknown_requested_key_raises_and_names_the_valid_ones():
    """Check that an unknown requested key raises and names the valid ones."""
    with pytest.raises(ValueError) as error:
        derive(_RUNTIME, present={}, requested=["typo"])
    assert all(key in str(error.value) for key in DEFAULT_REGISTRY.names())


def _optional_intel_llvm() -> InMemoryDependencySource:
    """Return a source whose only toolchain is optional."""
    return InMemoryDependencySource(
        [Dependency(name="intel-llvm", required=False, owner="sushidsp")])


def test_an_optional_toolchain_is_not_installed_unasked():
    """Check that an optional toolchain is not installed unasked."""
    assert _keys(_optional_intel_llvm()) == []


def test_an_optional_toolchain_is_installed_when_requested():
    """Check that an optional toolchain is installed when it is requested."""
    assert _keys(_optional_intel_llvm(), requested=["intel-llvm"]) == ["intel-llvm"]


def test_a_source_declaring_no_toolchain_selects_none():
    """Check that a source declaring no toolchain selects none."""
    assert _keys(InMemoryDependencySource([Dependency(name="sdl2", owner="sushidsp")])) == []


def _with_gpu_dependency() -> InMemoryDependencySource:
    """Return the runtime's toolchains plus one GPU-only dependency."""
    return InMemoryDependencySource([*_RUNTIME.all(), Dependency(name="cuda", gpu_only=True, owner="sushiruntime")])


def test_gpu_turns_on_when_a_gpu_only_dependency_is_declared():
    """Check that gpu turns on when a gpu only dependency is declared."""
    assert derive(_with_gpu_dependency(), present={}).gpu is True


def test_gpu_stays_off_when_nothing_declared_needs_one():
    """Check that gpu stays off when nothing declared needs one."""
    assert derive(_RUNTIME, present={}).gpu is False


def test_a_shared_fragment_cannot_select_a_toolchain():
    """Check that a shared fragment cannot select a toolchain."""
    source = InMemoryDependencySource([Dependency(name="intel-llvm", owner="shared")])
    assert _keys(source) == []


def test_the_keys_of_a_selection_follow_the_table_order():
    """Check that a selection made from keys gives them back in table order."""
    assert enabled_keys(selection_of(["oneapi", "intel-llvm"])) == ["intel-llvm", "oneapi"]


def test_no_component_stands_for_the_gpus():
    """Check that the devices, and not a box to tick, decide which toolkits are installed."""
    assert [component.key for component in components()] == list(DEFAULT_REGISTRY.names())
    assert (selection_of([]).gpu, selection_of([], gpu=False).gpu) == (True, False)
