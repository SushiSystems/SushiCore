# test_download_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Every download of an install run answers one contract."""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.provision.download_stage import DownloadStage
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.nvidia_tools_stage import NvidiaToolsStage
from sushicore.provision.processor_stage import ProcessorStage

pytestmark = pytest.mark.small


@pytest.mark.parametrize("stage", [ProcessorStage, NvidiaToolsStage])
def test_a_stage_answers_the_contract_the_steps_ask(stage):
    """Check that the detect and install steps can take either stage without knowing which."""
    assert isinstance(stage(InMemoryDependencySource([]), RecordingConsole()), DownloadStage)
