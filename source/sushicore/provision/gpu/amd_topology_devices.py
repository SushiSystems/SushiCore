# amd_topology_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the AMD GPUs of a Linux machine from the topology of the amdgpu driver."""

from __future__ import annotations

import dataclasses
import logging
import typing
from pathlib import Path

from ...devices import DeviceKind, DeviceSource, MachineDevice
from .amd_hardware import K_KFD_NODES, target_name

_log = logging.getLogger(__name__)

#: The kinds of memory that are the GPU's own: the part the processor can reach, and the rest.
K_OWN_MEMORY = (1, 2)


def _properties(path: Path) -> dict[str, int]:
    """Return the numbers of a properties file by their names; empty when it cannot be read."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        _log.info("%s could not be read (%s: %s)", path, type(error).__name__, error)
        return {}
    pairs = (line.split() for line in lines)
    return {pair[0]: int(pair[1]) for pair in pairs if len(pair) == 2 and pair[1].isdigit()}


def _address(node: dict[str, int]) -> str:
    """Return the address on the bus the numbers of *node* stand for."""
    location = node.get("location_id", 0)
    return (f"{node.get('domain', 0):04x}:{location >> 8 & 0xFF:02x}:"
            f"{location >> 3 & 0x1F:02x}.{location & 7:x}")


@typing.final
class AmdTopologyDevices:
    """The GPUs the amdgpu driver computes on.

    Args:
        adapters: The AMD display adapters, which know the names the driver does not state.
        nodes: The folder with one folder for each processor and GPU.
    """

    def __init__(self, adapters: DeviceSource, nodes: Path = K_KFD_NODES) -> None:
        """Store where the names and the topology are read."""
        self._adapters = adapters
        self._nodes = nodes

    def devices(self) -> tuple[MachineDevice, ...]:
        """Return the GPUs in the order of their nodes; empty when there is no driver."""
        folders = sorted((path.parent for path in self._nodes.glob("*/properties")),
                         key=lambda folder: (len(folder.name), folder.name))
        nodes = [(folder, _properties(folder / "properties")) for folder in folders]
        gpus = [(folder, node) for folder, node in nodes if node.get("gfx_target_version")]
        if not gpus:
            return ()
        named = {adapter.pci: adapter for adapter in self._adapters.devices()}
        return tuple(self._device(folder, node, named) for folder, node in gpus)

    def _device(self, folder: Path, node: dict[str, int],
                named: dict[str, MachineDevice]) -> MachineDevice:
        """Return the GPU of *node*, called as the adapter at its address is."""
        architecture, pci = target_name(node["gfx_target_version"]), _address(node)
        adapter = named.get(pci) or MachineDevice(DeviceKind.CARD, f"AMD {architecture}", "amd")
        banks = [_properties(path) for path in folder.glob("mem_banks/*/properties")]
        return dataclasses.replace(
            adapter, pci=pci, architecture=architecture,
            kind=DeviceKind.INTEGRATED if node.get("cpu_cores_count") else adapter.kind,
            memory_bytes=sum(bank.get("size_in_bytes", 0) for bank in banks
                             if bank.get("heap_type") in K_OWN_MEMORY))
