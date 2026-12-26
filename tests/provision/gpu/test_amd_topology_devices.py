# test_amd_topology_devices.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading the GPUs of the amdgpu driver's topology."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceKind, MachineDevice
from sushicore.devices.device_source_memory import InMemoryDeviceSource
from sushicore.provision.gpu.amd_topology_devices import AmdTopologyDevices

pytestmark = pytest.mark.medium

K_ADAPTERS = InMemoryDeviceSource(
    MachineDevice(DeviceKind.CARD, "AMD Radeon RX 9060 XT", "amd", pci="0000:03:00.0"),
    MachineDevice(DeviceKind.INTEGRATED, "AMD Raphael", "amd", pci="0000:11:00.0"))


def _node(nodes, name: str, properties: str, *banks: str) -> None:
    """Write one node of the topology with the properties of its memory banks."""
    for index, bank in enumerate((properties, *banks)):
        folder = nodes / name if index == 0 else nodes / name / "mem_banks" / str(index - 1)
        folder.mkdir(parents=True)
        (folder / "properties").write_text(bank, encoding="utf-8")


def test_a_gpu_is_the_adapter_at_its_address(tmp_path):
    """Joins the ISA and the memory of a node with the name and the kind of its adapter."""
    _node(tmp_path, "0", "cpu_cores_count 12\ngfx_target_version 0\n", "heap_type 0\nsize_in_bytes 99")
    _node(tmp_path, "1", "gfx_target_version 120000\nlocation_id 768\ndomain 0\n",
          "heap_type 1\nsize_in_bytes 17179869184\nflags 0\n")
    _node(tmp_path, "10", "gfx_target_version 100306\nlocation_id 4352\n",
          "heap_type 1\nsize_in_bytes 536870912", "heap_type 0\nsize_in_bytes 99")
    assert AmdTopologyDevices(K_ADAPTERS, tmp_path).devices() == (
        MachineDevice(DeviceKind.CARD, "AMD Radeon RX 9060 XT", "amd", "gfx1200", 16 << 30,
                      pci="0000:03:00.0"),
        MachineDevice(DeviceKind.INTEGRATED, "AMD Raphael", "amd", "gfx1036", 512 << 20,
                      pci="0000:11:00.0"))


def test_a_gpu_without_an_adapter_is_called_by_its_isa(tmp_path):
    """Lists an accelerator that drives no display, and a node that is processor and GPU in one."""
    _node(tmp_path, "0", "cpu_cores_count 8\ngfx_target_version 90000\nlocation_id 1024\n")
    _node(tmp_path, "1", "gfx_target_version 90010\nlocation_id 8449\ndomain 1\n")
    assert AmdTopologyDevices(InMemoryDeviceSource(), tmp_path).devices() == (
        MachineDevice(DeviceKind.INTEGRATED, "AMD gfx900", "amd", "gfx900", pci="0000:04:00.0"),
        MachineDevice(DeviceKind.CARD, "AMD gfx90a", "amd", "gfx90a", pci="0001:21:00.1"))


def test_a_machine_without_the_driver_has_none(tmp_path):
    """Asks for no adapter when there is no GPU to name."""
    adapters = InMemoryDeviceSource()
    assert AmdTopologyDevices(adapters, tmp_path / "nodes").devices() == ()
    assert adapters.asked == 0
