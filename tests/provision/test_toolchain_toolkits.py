# test_toolchain_toolkits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what a GPU needs once the toolchain of a module is known."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.devices import MakerToolkit
from sushicore.devices.device_toolkits_memory import InMemoryDeviceToolkits
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.toolchain_toolkits import ToolchainToolkits
from sushicore.provision.toolchains.registry import ToolchainRegistry, UnknownToolchainError

from .toolchains.invented_toolchain import invented_row

pytestmark = pytest.mark.small

K_OWN = MakerToolkit("its own tools", Path("/own"))
K_CUDA = MakerToolkit("CUDA", Path("/cuda"))
K_ROCM = MakerToolkit("ROCm", Path("/rocm"))


class _Own:
    """The tools of a toolchain, always there."""

    def locate(self, cfg):
        """Return them."""
        return K_OWN


def _toolkits(chosen: str) -> ToolchainToolkits:
    """Return a machine with both makers' toolkits and two toolchains, *chosen* in use."""
    registry = ToolchainRegistry((invented_row("bundle"),
                                  invented_row("bringer", own_tools={"nvidia": _Own()})))
    return ToolchainToolkits(
        lambda: ProvisionSettings(platform="linux", toolchain=chosen),
        lambda cfg: InMemoryDeviceToolkits(nvidia=K_CUDA, amd=K_ROCM), registry)


@pytest.mark.parametrize(("chosen", "maker", "expected"), [
    ("bringer", "nvidia", K_OWN), ("bringer", "amd", K_ROCM), ("bundle", "nvidia", K_CUDA),
], ids=["what the toolchain brings", "a maker it brings nothing for", "a toolchain that brings none"])
def test_the_tools_a_toolchain_brings_stand_in_for_the_toolkit(chosen, maker, expected):
    """Check whose tools compile for a GPU."""
    assert _toolkits(chosen).toolkit_of(maker, ("sm_86",)) == expected


def test_a_toolchain_nobody_knows_is_named():
    """Check that a wrong setting is not read as a missing toolkit."""
    with pytest.raises(UnknownToolchainError, match="nothing"):
        _toolkits("nothing").toolkit_of("nvidia", ("sm_86",))
