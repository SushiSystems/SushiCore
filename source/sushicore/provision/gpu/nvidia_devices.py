# nvidia_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the NVIDIA GPUs of a machine through ``nvidia-smi``."""

from __future__ import annotations

import logging
import typing

from ...devices import DeviceKind, MachineDevice
from ...proc import CommandRunner
from ...quiet_runner import quiet_runner

_log = logging.getLogger(__name__)

#: What is asked of each GPU, in the order of the columns.
K_COLUMNS = "name,compute_cap,uuid,pci.bus_id,memory.total"

#: Seconds the query may take.
K_QUERY_TIMEOUT = 60

#: The driver of a GPU inside a processor, which ``nvidia-smi`` writes behind its name.
K_PROCESSOR_DRIVER = "(nvgpu)"


def parse_devices(table: str) -> tuple[MachineDevice, ...]:
    """Return the GPU of each row of *table*; a row that is not in the form is left out.

    Args:
        table: The columns of :data:`K_COLUMNS` as comma-separated text without header and units.
    """
    devices = []
    for line in table.splitlines():
        cells = [cell.strip() for cell in line.split(",")]
        if len(cells) != len(K_COLUMNS.split(",")):
            continue
        name, capability, uuid, pci, mebibytes = cells
        domain, _, place = pci.lower().partition(":")
        devices.append(MachineDevice(
            DeviceKind.INTEGRATED if K_PROCESSOR_DRIVER in name else DeviceKind.CARD,
            name, "nvidia",
            architecture=(f"sm_{capability.replace('.', '')}"
                          if capability.replace(".", "").isdigit() else ""),
            memory_bytes=int(mebibytes) << 20 if mebibytes.isdigit() else 0,
            uuid=uuid.lower().removeprefix("gpu-").replace("-", "") if "-" in uuid else "",
            pci=f"{domain[-4:]}:{place}" if place else ""))
    return tuple(devices)


@typing.final
class NvidiaDevices:
    """The GPUs the NVIDIA driver knows.

    Args:
        runner: Runs ``nvidia-smi``; the quiet runner when None.
    """

    def __init__(self, runner: CommandRunner | None = None) -> None:
        """Store what runs the query."""
        self._runner = runner or quiet_runner()

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the GPUs; empty when there is no driver to ask."""
        code, out, err = self._runner.capture(
            ["nvidia-smi", f"--query-gpu={K_COLUMNS}", "--format=csv,noheader,nounits"],
            timeout=K_QUERY_TIMEOUT)
        if code != 0:
            _log.info("nvidia-smi did not answer (exit %d: %s)", code, err.strip())
            return ()
        return parse_devices(out)
