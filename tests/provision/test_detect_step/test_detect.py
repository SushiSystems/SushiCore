# test_detect.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What the detect step's inventory rows say, and in what order."""

from __future__ import annotations

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.fragments import SHARED_OWNER, Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.install_context import InstallContext
from sushicore.provision.detect_step import DetectStep


pytestmark = pytest.mark.small


def dep(name: str, owner: str = SHARED_OWNER, *, provides: str = "",
        required: bool = True, linux_apt=(), windows_vcpkg=(),
        check_cmd=()) -> Dependency:
    """Build one :class:`Dependency` with the fields a test cares about."""
    return Dependency(
        name=name,
        description=f"{name} (test)",
        required=required,
        gpu_only=False,
        linux_apt=list(linux_apt),
        windows_vcpkg=list(windows_vcpkg),
        check_cmd=list(check_cmd),
        owner=owner,
        provides=provides,
    )


_TOOLCHAIN_ROWS = [
    ("intel-llvm", False, ""), ("adaptivecpp", False, ""),
    ("oneapi", False, ""), ("cuda", False, ""),
]


def _no_sycl_compiler(cfg, home):
    """Report a machine that has no SYCL compiler, without running one."""
    return (None, "")


def _step(src, console):
    """Build a DetectStep with fixed toolchain and GPU-vendor probes."""
    return DetectStep(src, managers=[],
                      toolchain_status=lambda cfg, gpu: _TOOLCHAIN_ROWS,
                      sycl_compiler=_no_sycl_compiler,
                      gpu_vendor=lambda: "none", console=console)


def _ctx():
    """Build a Linux install context with no probed tool paths."""
    return InstallContext(cfg=ProvisionSettings(platform="linux"))


def test_undeclared_toolchains_are_not_needed(recording_console):
    """Check that undeclared toolchains are not needed."""
    src = InMemoryDependencySource([dep("cmake")])
    rows = _step(src, recording_console).inventory_rows(_ctx(), src.all())
    status = {name: s for name, s, _o, _d in rows}
    assert status["intel-llvm"] == "NOT NEEDED" and status["cuda"] == "NOT NEEDED"


def test_declared_toolchains_are_missing_when_absent(recording_console):
    """Check that declared toolchains are missing when absent."""
    src = InMemoryDependencySource([dep("intel-llvm", "sushiruntime")])
    rows = _step(src, recording_console).inventory_rows(_ctx(), src.all())
    assert dict((n, s) for n, s, _o, _d in rows)["intel-llvm"] == "MISSING"


def test_rows_are_grouped_by_owner_in_dependency_order(recording_console):
    """Check that rows are grouped by owner in dependency order."""
    src = InMemoryDependencySource([dep("a", "sushiai"), dep("r", "sushiruntime"), dep("cmake")],
                       depends_on={"sushiai": ["sushiruntime"]})
    ctx = InstallContext(cfg=ProvisionSettings(platform="linux"))
    owners = [o for _n, _s, o, _d in _step(src, recording_console).inventory_rows(ctx, src.all())]
    first_index = {o: owners.index(o) for o in dict.fromkeys(owners)}
    assert first_index["shared"] < first_index["sushiruntime"] < first_index["sushiai"]


def test_a_toolchain_whose_capability_another_provides_is_not_needed(recording_console):
    """Check that a toolchain whose capability another provides is not needed."""
    src = InMemoryDependencySource([dep("intel-llvm", "sushiruntime", provides="sycl-toolchain"),
                        dep("adaptivecpp", "sushiruntime", provides="sycl-toolchain")])
    step = DetectStep(src, managers=[], gpu_vendor=lambda: "none",
                      sycl_compiler=_no_sycl_compiler,
                      toolchain_status=lambda cfg, gpu: [
                          ("intel-llvm", True, "intel/llvm"), ("adaptivecpp", False,
                                                               "acpp")], console=recording_console)
    rows = {name: (state, detail) for name, state, _o, detail in
            step.inventory_rows(_ctx(), src.all())}
    assert rows["intel-llvm"][0] == "OK"
    assert rows["adaptivecpp"] == ("NOT NEEDED", "acpp (intel-llvm provides sycl-toolchain)")


def test_every_member_of_an_unsatisfied_capability_is_missing(recording_console):
    """Check that every member of an unsatisfied capability is missing."""
    src = InMemoryDependencySource([dep("intel-llvm", "sushiruntime", provides="sycl-toolchain"),
                        dep("adaptivecpp", "sushiruntime", provides="sycl-toolchain")])
    step = DetectStep(src, managers=[], gpu_vendor=lambda: "none",
                      sycl_compiler=_no_sycl_compiler,
                      toolchain_status=lambda cfg, gpu: [
                          ("intel-llvm", False, ""), ("adaptivecpp", False,
                                                      "")], console=recording_console)
    states = {name: state for name, state, _o, _d in step.inventory_rows(_ctx(), src.all())}
    assert (states["intel-llvm"], states["adaptivecpp"]) == ("MISSING", "MISSING")
