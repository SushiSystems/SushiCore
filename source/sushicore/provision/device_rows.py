# device_rows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Writes the rows of the inventory that say what each GPU is used for and what it still needs."""

from __future__ import annotations

from collections import Counter

from rich.markup import escape

from ..devices import (
    DeviceKind, DeviceLevel, DeviceSelection, DeviceToolkits, MachineDevice, SelectedDevice,
    TargetArchitecture, word_for,
)
from .fragments import SHARED_OWNER
from .inventory_row import K_MISSING, K_NOT_NEEDED, K_OK, InventoryRow

#: What the table says on a machine whose GPUs nobody can name, or that has none.
K_NO_GPU = ("GPU", K_NOT_NEEDED, SHARED_OWNER, "none here; kernels are compiled for the processor")


def device_rows(selection: DeviceSelection, toolkits: DeviceToolkits,
                command: str) -> list[InventoryRow]:
    """Return a row for each GPU and for each architecture compiled for without one.

    Args:
        toolkits: Knows what the GPUs of each maker need.
        command: The command that sets a level, such as ``sb devices``; empty leaves the hints out.
    """
    machine = tuple(entry.device for entry in selection.devices)
    names = Counter(device.name for device in machine)
    rows = [_device_row(entry, _label(entry.device, names), toolkits,
                        _hint(command, entry, machine))
            for entry in selection.devices if entry.device.kind.is_gpu]
    for target in selection.targets:
        off = f"`{command} {target.name} auto` leaves it out" if command else ""
        level = f"{DeviceLevel.BUILD.value}, for a card that is not here"
        rows.append((target.name, *_served(level, target, toolkits, off)))
    return rows or [K_NO_GPU]


def _device_row(entry: SelectedDevice, label: str, toolkits: DeviceToolkits,
                hint: str) -> InventoryRow:
    """Return the row of one GPU, named *label*."""
    if entry.level.includes(DeviceLevel.BUILD):
        target = TargetArchitecture(entry.device.maker, entry.device.architecture)
        return (label, *_served(entry.level.value, target, toolkits, hint))
    where = ", inside the processor" if entry.device.kind is DeviceKind.INTEGRATED else ""
    return (label, K_NOT_NEEDED, SHARED_OWNER, _joined(f"{entry.level.value}{where}", hint))


def _served(level: str, target: TargetArchitecture, toolkits: DeviceToolkits,
            hint: str) -> tuple[str, str, str]:
    """Return the status, the owner and the detail of something kernels are compiled for."""
    toolkit = toolkits.toolkit_of(target.maker, (target.name,) if target.name else ())
    if toolkit is None:
        return K_OK, SHARED_OWNER, _joined(level, "its driver is all it needs")
    if toolkit.folder is not None:
        folder = escape(str(toolkit.folder))
        return K_OK, SHARED_OWNER, _joined(level, f"{toolkit.name} in {folder}")
    cost = f", {toolkit.cost}" if toolkit.cost else ""
    unfit = (f" and not the one in {escape(str(toolkit.unfit_folder))}"
             if toolkit.unfit_folder is not None else "")
    return K_MISSING, SHARED_OWNER, _joined(level, f"needs {toolkit.name}{unfit}{cost}", hint)


def _hint(command: str, entry: SelectedDevice, machine: tuple[MachineDevice, ...]) -> str:
    """Return how to turn the device on when it is off, and off when it is on."""
    if not command:
        return ""
    word = word_for(entry.device, machine)
    named = f'{command} "{word}"' if " " in word else f"{command} {word}"
    if entry.level is DeviceLevel.OFF:
        return f"`{named} {DeviceLevel.SHARE.value}` adds it"
    return f"`{named} {DeviceLevel.OFF.value}` leaves it out"


def _label(device: MachineDevice, names: Counter[str]) -> str:
    """Return the name of a device, with its address or id where two devices share the name."""
    if names[device.name] < 2:
        return escape(device.name)
    return escape(f"{device.name} ({device.pci or device.uuid[:8]})")


def _joined(*parts: str) -> str:
    """Return the parts that say something, with a semicolon between them."""
    return "; ".join(part for part in parts if part)
