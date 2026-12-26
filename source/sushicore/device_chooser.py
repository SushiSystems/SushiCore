# device_chooser.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the devices of this machine and writes the levels a person chooses."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, final

from .command_surface.devices_service import DevicesRequest
from .device_picker import DevicePicker
from .devices import (
    K_RUN_VARIABLE, ChoiceFormatError, ChoiceStore, ChosenDevice, ChosenRule, DeviceChoice,
    DeviceLevel, DeviceName, DeviceSelection, DevicesError, DeviceSource, DeviceToolkits,
    MachineDevice, SelectionReader,
)
from .devices.choice_editor import ChoiceEditor
from .devices.device_name import unknown_device
from .devices.device_setting import K_AUTO, K_MAIN, K_SETTINGS
from .environment import Environment
from .tree_size import size_text

K_COLUMNS = ("Main", "Device", "Kind", "Architecture", "Memory", "Level", "Set by")

#: What stands in the last column for a choice whose device is gone.
K_ABSENT = "you; not in the machine"


@final
class DeviceChooser:
    """The service behind ``<cli> devices`` of every program that runs or builds kernels."""

    def __init__(self, *, program: str, console: Any, source: DeviceSource, store: ChoiceStore,
                 environment: Environment, picker: DevicePicker, toolkits: DeviceToolkits,
                 setup: str, folder_size: Callable[[Path], int]) -> None:
        """Bind the command to one machine and one CLI.

        Args:
            program: The CLI's command, such as ``sb``.
            console: The CLI's console; its ``table`` lists the devices.
            source: Lists the devices of the machine.
            store: Keeps the choice.
            environment: The variables of this command.
            picker: Sets every device in one view.
            toolkits: Knows what the GPUs of each maker need.
            setup: The word of the program's command that installs a toolkit, such as ``setup``;
                empty for a program that installs none.
            folder_size: Returns the bytes in a folder.
        """
        self._program = program
        self._console = console
        self._source = source
        self._store = store
        self._environment = environment
        self._picker = picker
        self._toolkits = toolkits
        self._setup = setup
        self._folder_size = folder_size

    def devices(self, request: DevicesRequest) -> int:
        """List the devices, or change the choice as *request* says and list them then."""
        name = (request.name or "").strip()
        setting = (request.setting or "").strip().lower()
        try:
            if request.choose:
                return self._pick()
            if name.lower() == K_AUTO:
                return self._forget_all(setting)
            return self._change(name, setting) if setting else self._list(name)
        except DevicesError as error:
            self._console.error(str(error))
            return 1

    def _list(self, name: str) -> int:
        """Print the devices as a program started now gets them; those *name* fits when given."""
        machine = self._source.devices()
        shown = DeviceName(name).among(machine) if name else machine
        if not shown:
            raise unknown_device(name, machine)
        selection = SelectionReader(self._source, self._store, self._environment,
                                    self._console.warn).select(machine)
        variable = self._environment.get(K_RUN_VARIABLE)
        rows = _rows(selection, shown, K_RUN_VARIABLE if variable else "")
        if not name and not variable:
            absent = ChoiceEditor(machine).absent(self._stored_or_none())
            rows.extend(_absent_rows(selection, absent))
        self._table(rows)
        self._say_missing(selection)
        self._warn_outranked()
        self._console.info(f"Change one with `{self._program} devices <name> "
                           f"<{'|'.join(K_SETTINGS)}>`, or all with "
                           f"`{self._program} devices --choose`.")
        return 0

    def _pick(self) -> int:
        """Let the person set every device, and keep what they saved."""
        machine, before = self._source.devices(), self._stored()
        after = self._picker.pick(machine, before)
        if after is None:
            self._console.info("Nothing changed.")
            return 0
        return self._keep(machine, before, after)

    def _change(self, name: str, setting: str) -> int:
        """Change the choice for the devices *name* fits."""
        if setting not in K_SETTINGS:
            raise DevicesError(f"'{setting}' is no level. Say one of: {', '.join(K_SETTINGS)}.")
        machine, before = self._source.devices(), self._stored()
        editor = ChoiceEditor(machine)
        if setting == K_MAIN:
            after = editor.main_named(before, name)
        elif setting == K_AUTO:
            after = editor.forget_named(before, name)
        else:
            after = editor.level_named(before, name, DeviceLevel(setting))
        return self._keep(machine, before, after)

    def _forget_all(self, setting: str) -> int:
        """Forget every choice, also one that cannot be read."""
        if setting not in ("", K_AUTO):
            raise DevicesError(f"`{self._program} devices {K_AUTO}` takes no level; it leaves "
                               "every device to the automatic rule.")
        return self._keep(self._source.devices(), self._stored_or_none(), DeviceChoice())

    def _keep(self, machine: Sequence[MachineDevice], before: DeviceChoice,
              after: DeviceChoice) -> int:
        """Store *after*, print the devices with it and say what the change brings."""
        self._store.write(after)
        old, new = ChosenRule(before).select(machine), ChosenRule(after).select(machine)
        self._table(_rows(new, machine, "")
                    + _absent_rows(new, ChoiceEditor(machine).absent(after)))
        self._console.success(f"The choice is in {self._store.where()}, for every Sushi program.")
        if _compiled(old) != _compiled(new):
            self._console.info("The next build compiles its kernels again, for the new set of "
                               f"architectures. A card at '{DeviceLevel.BUILD.value}' keeps its "
                               "kernels and is not computed on.")
        self._say_missing(new)
        self._say_kept(old, new)
        if new.main() is None:
            self._console.warn("No device computes any more, so a program that needs one stops. "
                               f"Turn one on, or say `{self._program} devices {K_AUTO}`.")
        self._warn_outranked()
        return 0

    def _say_missing(self, selection: DeviceSelection) -> None:
        """Name each toolkit that is not here yet and the command that installs it."""
        for maker in selection.makers():
            toolkit = self._toolkits.toolkit_of(maker, selection.architectures(maker))
            if toolkit is not None and toolkit.folder is None:
                cost = f", {toolkit.cost}" if toolkit.cost else ""
                state = (", which is not installed" if toolkit.unfit_folder is None
                         else f" and not the one in {toolkit.unfit_folder}")
                installer = (f"`{self._program} {self._setup}`" if self._setup
                             else "The setup of a program that compiles such kernels")
                self._console.info(f"Kernels for the GPUs of '{maker}' need {toolkit.name}{state}. "
                                   f"{installer} installs it{cost}.")

    def _say_kept(self, old: DeviceSelection, new: DeviceSelection) -> None:
        """Name the folder of each toolkit no kernel needs any more; nothing is deleted."""
        for maker in sorted(set(old.makers()).difference(new.makers())):
            toolkit = self._toolkits.toolkit_of(maker, old.architectures(maker))
            if toolkit is None or toolkit.folder is None:
                continue
            size = ""
            if toolkit.is_ours:
                size = (f" and takes {size_text(self._folder_size(toolkit.folder))}. "
                        "Delete the folder if you will not need it again")
            self._console.info(f"No kernel needs {toolkit.name} any more. It stays in "
                               f"{toolkit.folder}{size}.")

    def _table(self, rows: list[list[str]]) -> None:
        """Print *rows* under the columns of the command."""
        self._console.table(list(K_COLUMNS), rows, "Devices")

    def _stored(self) -> DeviceChoice:
        """Return the stored choice; one that cannot be read is not written over."""
        try:
            return self._store.read()
        except ChoiceFormatError as error:
            raise DevicesError(
                f"{self._store.where()} cannot be read, so it stays as it is: {error}. "
                f"`{self._program} devices {K_AUTO}` replaces it with an empty one.") from error

    def _stored_or_none(self) -> DeviceChoice:
        """Return the stored choice, or an empty one in place of one that cannot be read."""
        try:
            return self._store.read()
        except ChoiceFormatError:
            return DeviceChoice()

    def _warn_outranked(self) -> None:
        """Say when the variable of this command outranks the stored choice."""
        if words := self._environment.get(K_RUN_VARIABLE):
            self._console.warn(f"{K_RUN_VARIABLE}={words} outranks the stored choice for whatever "
                               "is started from here.")


def _rows(selection: DeviceSelection, shown: Sequence[MachineDevice], by: str) -> list[list[str]]:
    """Return one row for each device in *shown*; *by* names who set them all, if one thing did."""
    return [_row(entry.device, entry.level.value, entry.is_main,
                 by or ("you" if entry.is_chosen else "automatic"))
            for entry in selection.devices if entry.device in shown]


def _absent_rows(selection: DeviceSelection, gone: Sequence[ChosenDevice]) -> list[list[str]]:
    """Return one row for each choice whose device is not here, and for each architecture alone."""
    return [*(_row(chosen.device, chosen.level.value if chosen.level else "", chosen.is_main,
                   K_ABSENT)
              for chosen in gone),
            *(["", target.name, "", target.name, "", DeviceLevel.BUILD.value, K_ABSENT]
              for target in selection.targets)]


def _row(device: MachineDevice, level: str, is_main: bool, by: str) -> list[str]:
    """Return the cells of one device."""
    memory = f"{device.memory_bytes / (1 << 30):.0f} GB" if device.memory_bytes else ""
    return ["yes" if is_main else "", device.name, device.kind.value, device.architecture, memory,
            level, by]


def _compiled(selection: DeviceSelection) -> dict[str, tuple[str, ...]]:
    """Return what kernels are compiled for, by maker."""
    return {maker: selection.architectures(maker) for maker in selection.makers()}
