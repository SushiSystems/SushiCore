# test_registered_toolkits.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the toolkit of a maker is found through the backends."""

from pathlib import Path

import pytest

from sushicore.devices import MakerToolkit
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.gpu.backend import GpuBackendSpec, ToolkitInstall
from sushicore.provision.gpu.backend_memory import InMemoryToolkitLocator
from sushicore.provision.gpu.registry import Registry
from sushicore.provision.gpu.toolkit_offer import ToolkitOffer
from sushicore.provision.registered_toolkits import RegisteredToolkits

pytestmark = pytest.mark.small

K_HOME = Path("/home/sushi")


def _toolkits(folder: Path | None, platform: str = "linux",
              is_fitting: bool = True) -> RegisteredToolkits:
    """Return a machine whose one backend serves ``amd`` on Linux, installed in *folder*."""
    locator = InMemoryToolkitLocator(folder and ToolkitInstall(folder, None),
                                     is_fitting=is_fitting)
    spec = GpuBackendSpec("rocm", "amd", locator, "", lambda install: {}, "", (),
                          toolkit=ToolkitOffer("ROCm", ("linux",), "a long download"))
    return RegisteredToolkits(ProvisionSettings(platform=platform), Registry((spec,)),
                              dependency_home=DependencyHome(lambda: K_HOME))


@pytest.mark.parametrize(("folder", "is_ours"), [
    (K_HOME / "rocm" / "7.1", True), (Path("/opt/rocm"), False),
], ids=["a setup's own", "of the distribution"])
def test_a_toolkit_on_the_disk_is_named_with_its_folder(folder, is_ours):
    """Tells a folder that holds the toolkit alone from one the system owns."""
    assert _toolkits(folder).toolkit_of("amd", ("gfx1200",)) == MakerToolkit(
        "ROCm", folder, "a long download", is_ours)


def test_a_toolkit_that_is_not_here_has_no_folder():
    """Names what is missing and what it costs."""
    assert _toolkits(None).toolkit_of("amd", ("gfx1200",)) == MakerToolkit(
        "ROCm", None, "a long download")


def test_a_toolkit_that_does_not_serve_the_gpus_is_missing_and_named():
    """Tells the person why one is needed beside the one they have."""
    assert _toolkits(Path("/opt/rocm"), is_fitting=False).toolkit_of(
        "amd", ("gfx1200",)) == MakerToolkit("ROCm", None, "a long download",
                                             unfit_folder=Path("/opt/rocm"))


def test_a_platform_the_offer_leaves_out_needs_nothing():
    """The driver is enough there, so nothing is missing."""
    assert _toolkits(None, "windows").toolkit_of("amd", ("gfx1200",)) is None
