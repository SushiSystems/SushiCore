# test_download_stages.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""An install run goes through every download no package manager and no toolchain brings."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.provision.download_stages import download_stages
from sushicore.provision.fragments import Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.machine_actions import MachineActions

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("entries", "expected"), [
    ((), False), (("intel-opencl-rt",), False), (("cuda-nvcc", "cuda-cudart"), True),
], ids=["no pin", "the processor's driver", "NVIDIA's tools"])
def test_the_devices_are_read_only_for_a_module_that_pins_tools_for_a_gpu(entries, expected):
    """Check that a module which compiles for no GPU never waits for its drivers."""
    source = InMemoryDependencySource([Dependency(name=name, owner="module") for name in entries])
    stages = download_stages(source, RecordingConsole(), MachineActions())
    assert any(stage.reads_devices for stage in stages) is expected
