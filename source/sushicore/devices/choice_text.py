# choice_text.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads and writes the text form of a choice of devices."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .device_choice import ChosenDevice, DeviceChoice
from .device_kind import DeviceKind
from .device_level import DeviceLevel
from .errors import ChoiceFormatError, UnknownVersionError
from .machine_device import MachineDevice
from .target_architecture import TargetArchitecture

#: The version this module writes, and the newest it reads.
K_FORMAT_VERSION = 1

#: The lines of a block that describe the device, with what reads each value.
K_DEVICE_FIELDS: Mapping[str, Callable[[str], Any]] = {
    "kind": DeviceKind, "maker": str, "name": str, "architecture": str, "memory_bytes": int,
    "uuid": str, "pci": str,
}

#: Every line a block may hold, with what reads its value.
K_BLOCK_LINES: Mapping[str, Callable[[str], Any]] = {
    **K_DEVICE_FIELDS, "level": DeviceLevel, "main": lambda _: True,
}


def read_choice(text: str) -> DeviceChoice:
    """Return the choice *text* holds.

    Raises:
        UnknownVersionError: When a newer program wrote it.
        ChoiceFormatError: When a line is not in the form; the message names the line.
    """
    lines = [(number, line.strip()) for number, line in enumerate(text.splitlines(), 1)
             if line.strip()]
    _check_version(lines[0] if lines else (1, ""))
    devices: list[ChosenDevice] = []
    targets: list[TargetArchitecture] = []
    block: dict[str, Any] | None = None
    for number, line in lines[1:]:
        word, _, value = line.partition(" ")
        if block is not None:
            if word == "end":
                devices.append(_device(number, block))
                block = None
            elif word in block:
                raise ChoiceFormatError(f"line {number}: '{word}' stands twice in one device")
            else:
                block[word] = _block_value(number, word, value.strip())
        elif line == "device":
            block = {}
        elif word == "architecture_only" and len(value.split()) == 2:
            targets.append(TargetArchitecture(*value.split()))
        else:
            raise ChoiceFormatError(f"line {number}: '{line}' is not expected here")
    if block is not None:
        raise ChoiceFormatError("the last device has no 'end'")
    if sum(chosen.is_main for chosen in devices) > 1:
        raise ChoiceFormatError("two devices are the main one")
    return DeviceChoice(tuple(devices), tuple(targets))


def write_choice(choice: DeviceChoice) -> str:
    """Return the text of *choice*; the same choice always gives the same text."""
    blocks = [f"format_version {K_FORMAT_VERSION}"]
    for chosen in choice.devices:
        fields = [f"{name} {_word(value)}" for name in K_DEVICE_FIELDS
                  if (value := getattr(chosen.device, name))]
        if chosen.level is not None:
            fields.append(f"level {chosen.level.value}")
        if chosen.is_main:
            fields.append("main")
        blocks.append("\n".join(["device", *fields, "end"]))
    blocks.extend(f"architecture_only {target.maker} {target.name}" for target in choice.targets)
    return "\n\n".join(blocks) + "\n"


def _check_version(first: tuple[int, str]) -> None:
    """Raise unless the *first* line states a version this module reads."""
    number, line = first
    word, _, value = line.partition(" ")
    if word != "format_version" or not value.isdigit():
        raise ChoiceFormatError(f"line {number}: 'format_version <number>' has to come first")
    if int(value) > K_FORMAT_VERSION:
        raise UnknownVersionError(f"the choice has format version {value}, and this program reads "
                                  f"up to {K_FORMAT_VERSION}")
    if int(value) < 1:
        raise ChoiceFormatError(f"line {number}: there is no format version {value}")


def _block_value(number: int, word: str, value: str) -> Any:
    """Return what line *number* of a block, *word* followed by *value*, says."""
    read = K_BLOCK_LINES.get(word)
    if read is None:
        raise ChoiceFormatError(f"line {number}: a device has no '{word}'")
    try:
        return read(value)
    except ValueError as error:
        raise ChoiceFormatError(f"line {number}: {error}") from error


def _device(number: int, block: Mapping[str, Any]) -> ChosenDevice:
    """Return the device of *block*, which ends in line *number*."""
    if not block.get("kind") or not block.get("name"):
        raise ChoiceFormatError(f"line {number}: a device needs its kind and its name")
    fields = {name: block[name] for name in K_DEVICE_FIELDS if name in block}
    return ChosenDevice(MachineDevice(**fields), block.get("level"), "main" in block)


def _word(value: object) -> str:
    """Return *value* as a line holds it."""
    return value.value if isinstance(value, DeviceKind) else str(value)
