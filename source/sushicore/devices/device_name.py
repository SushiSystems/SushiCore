# device_name.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Fits a word a person typed to the devices of a machine."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import final

from .device_kind import DeviceKind
from .errors import AmbiguousDeviceError, UnknownDeviceError
from .machine_device import MachineDevice
from .target_architecture import target_named

#: The makers a word can name; such a word means their GPUs and no processor.
K_MAKERS = ("nvidia", "amd", "intel")

#: The words that name a kind.
K_KINDS = {kind.value: kind for kind in (DeviceKind.INTEGRATED, DeviceKind.PROCESSOR)}

#: The start of a device's id, as a driver prints it or as a choice holds it.
K_UUID = re.compile(r"(gpu-)?([0-9a-f]{8}[0-9a-f-]*)")

#: An address on the bus, the domain left out or not.
K_PCI = re.compile(r"([0-9a-f]{4}:)?[0-9a-f]{2}:[0-9a-f]{2}\.[0-9a-f]")

#: The part of a name a person calls a device by, such as the ``3080`` of an RTX 3080.
K_MODEL = re.compile(r"[A-Za-z]*\d\w{2,}")


def _plain(name: str) -> str:
    """Return *name* in lower case without spaces, hyphens and trademark signs."""
    return re.sub(r"[\s-]|\((r|tm)\)", "", name.lower())


@final
class DeviceName:
    """A maker, a kind, an architecture, the start of an id, an address, or a part of a name."""

    def __init__(self, word: str) -> None:
        """Keep the word as it was typed."""
        self._word = word.strip()

    def among(self, devices: Iterable[MachineDevice]) -> tuple[MachineDevice, ...]:
        """Return the devices the word fits, in their order; empty when it fits none.

        A device whose name ends with the word is meant alone, so ``3080`` is the RTX 3080 where an
        RTX 3080 Ti is beside it.
        """
        fits, listed = self._test(), tuple(devices)
        if fits is not None:
            return tuple(device for device in listed if fits(device))
        part = _plain(self._word)
        found = tuple(device for device in listed if part and part in _plain(device.name))
        return tuple(d for d in found if _plain(d.name).endswith(part)) or found

    def one_of(self, devices: Iterable[MachineDevice]) -> MachineDevice:
        """Return the one device the word fits.

        Raises:
            UnknownDeviceError: When it fits none.
            AmbiguousDeviceError: When it fits several; the message lists them.
        """
        listed = tuple(devices)
        found = self.among(listed)
        if not found:
            raise unknown_device(self._word, listed)
        if len(found) > 1:
            names = ", ".join(f"{device.name} ({device.uuid[:8] or device.pci})"
                              for device in found)
            raise AmbiguousDeviceError(f"'{self._word}' fits several devices: {names}. "
                                       "Type more of the name, or the start of the id.")
        return found[0]

    def _test(self) -> Callable[[MachineDevice], bool] | None:
        """Return the test of a word with a fixed meaning, or None for a part of a name."""
        word = self._word.lower()
        if word in K_MAKERS:
            return lambda device: device.kind.is_gpu and device.maker == word
        if word in K_KINDS:
            return lambda device: device.kind is K_KINDS[word]
        if target_named(word) is not None:
            return lambda device: device.architecture == word
        if K_PCI.fullmatch(word):
            return lambda device: device.pci.endswith(word)
        if match := K_UUID.fullmatch(word):
            start = match[2].replace("-", "")
            return lambda device: device.uuid.startswith(start)
        return None


def unknown_device(word: str, devices: Iterable[MachineDevice]) -> UnknownDeviceError:
    """Return the error for a *word* that fits none of *devices*, which its message lists."""
    names = ", ".join(device.name for device in devices) or "none"
    return UnknownDeviceError(f"No device of this machine is called '{word}'. It has: {names}.")


def word_for(device: MachineDevice, devices: Iterable[MachineDevice]) -> str:
    """Return the shortest usual word that fits *device* alone among *devices*.

    A kind comes first, then the model, the architecture, the address and the id; the whole name
    is what is left when none of them fits the device alone.
    """
    listed = tuple(devices)
    kind = device.kind.value if device.kind in K_KINDS.values() else ""
    words = (kind, *K_MODEL.findall(device.name), device.architecture, device.pci, device.uuid)
    return next((word for word in words if word and DeviceName(word).among(listed) == (device,)),
                device.name)
