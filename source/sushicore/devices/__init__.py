# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""One choice of the devices of a machine, for setup, the build and every program."""

from .automatic_rule import AutomaticRule
from .choice_store import K_CHOICE_FILE, ChoiceStore, FileChoiceStore
from .choice_text import K_FORMAT_VERSION, read_choice, write_choice
from .chosen_rule import ChosenRule
from .device_choice import ChosenDevice, DeviceChoice
from .device_kind import DeviceKind
from .device_level import DeviceLevel
from .device_name import DeviceName, word_for
from .device_selection import DeviceSelection, SelectedDevice
from .device_source import DeviceSource, EverySource, FirstSource
from .device_toolkits import DeviceToolkits
from .errors import (
    AmbiguousDeviceError, ChoiceFormatError, DevicesError, TargetFormatError, UnknownDeviceError,
    UnknownVersionError,
)
from .every_device_rule import EveryDeviceRule
from .kernel_targets import KernelTargets, read_targets, targets_of
from .machine_device import MachineDevice
from .maker_toolkit import MakerToolkit
from .named_rule import NamedRule
from .selection_reader import K_RUN_VARIABLE, SelectionReader
from .selection_rule import SelectionRule, pick_main
from .target_architecture import TargetArchitecture, target_named

__all__ = [
    "K_CHOICE_FILE", "K_FORMAT_VERSION", "K_RUN_VARIABLE", "AmbiguousDeviceError", "AutomaticRule",
    "ChoiceFormatError", "ChoiceStore", "ChosenDevice", "ChosenRule", "DeviceChoice", "DeviceKind",
    "DeviceLevel", "DeviceName", "DeviceSelection", "DeviceSource", "DeviceToolkits",
    "DevicesError", "EveryDeviceRule", "EverySource", "FileChoiceStore", "FirstSource",
    "KernelTargets", "MachineDevice", "MakerToolkit", "NamedRule", "SelectedDevice",
    "SelectionReader", "SelectionRule", "TargetArchitecture", "TargetFormatError",
    "UnknownDeviceError", "UnknownVersionError", "pick_main", "read_choice", "read_targets",
    "target_named", "targets_of", "word_for", "write_choice",
]
