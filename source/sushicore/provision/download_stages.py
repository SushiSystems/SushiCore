# download_stages.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the downloads an install run makes beside the packages and the toolchains."""

from __future__ import annotations

from .download_stage import DownloadStage
from .fragments import IDependencySource
from .machine_actions import MachineActions
from .nvidia_tools_stage import NvidiaToolsStage
from .processor_stage import ProcessorStage
from .provision_console import ProvisionConsole


def download_stages(source: IDependencySource, console: ProvisionConsole,
                    actions: MachineActions) -> tuple[DownloadStage, ...]:
    """Return every stage in the order a run goes through them; a new download adds its line."""
    return (ProcessorStage(source, console, read_processors=actions.read_processors),
            NvidiaToolsStage(source, console))
