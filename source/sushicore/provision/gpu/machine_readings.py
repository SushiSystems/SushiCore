# machine_readings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads what several makers' device lists need of a machine, each thing once."""

from __future__ import annotations

import functools
import typing

from ...proc import CommandRunner
from ...quiet_runner import quiet_runner
from ..host import current_host
from .opencl_gpu import OpenClGpu, read_opencl_gpus


@typing.final
class MachineReadings:
    """What the drivers and the operating system say, read when first asked for and then kept.

    Args:
        platform: The platform's name, as :class:`~sushicore.provision.config.ProvisionConfig`
            gives it.
        runner: Runs the queries; the quiet runner when None.
        adapters: Returns the display adapters, one to a line; the operating system's when None.
        opencl_gpus: Lists the GPUs of the OpenCL drivers; those of this machine when None.
    """

    def __init__(self, platform: str, *, runner: CommandRunner | None = None,
                 adapters: typing.Callable[[], str] | None = None,
                 opencl_gpus: typing.Callable[[], tuple[OpenClGpu, ...]] | None = None) -> None:
        """Store the platform and what reads each thing; nothing is read yet."""
        self.platform = platform
        self.runner = runner or quiet_runner()
        self.adapters = functools.cache(
            adapters or (lambda: current_host().display_adapter_names(self.runner)))
        self.opencl_gpus = functools.cache(opencl_gpus or (lambda: read_opencl_gpus(self.runner)))
