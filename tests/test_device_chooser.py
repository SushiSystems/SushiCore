# test_device_chooser.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what ``<cli> devices`` lists, writes and warns about."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.command_surface.devices_service import DevicesRequest
from sushicore.console_memory import RecordingConsole
from sushicore.device_chooser import DeviceChooser
from sushicore.device_picker_memory import InMemoryDevicePicker
from sushicore.devices import (
    ChosenDevice, DeviceChoice, DeviceLevel, MakerToolkit, TargetArchitecture,
)
from sushicore.devices.choice_store_memory import InMemoryChoiceStore
from sushicore.devices.device_source_memory import InMemoryDeviceSource
from sushicore.devices.device_toolkits_memory import InMemoryDeviceToolkits
from sushicore.environment_memory import MemoryEnvironment

from tests.devices.sample_devices import DESK, GEFORCE, GEFORCE_TI, PROCESSOR, RADEON

pytestmark = pytest.mark.small


class _Rig:
    """The command on the desk machine, with its choice in memory."""

    def __init__(self, stored: str | None = None, run: str | None = None,
                 picked: DeviceChoice | None = None, setup: str = "setup",
                 **toolkits: MakerToolkit) -> None:
        """Start with the text *stored* and the variable *run*; the picker answers *picked*."""
        self.console = RecordingConsole()
        self.store = InMemoryChoiceStore(stored)
        self.source = InMemoryDeviceSource(*DESK)
        self.picker = InMemoryDevicePicker(picked)
        self._chooser = DeviceChooser(
            program="sx", console=self.console, source=self.source, store=self.store,
            environment=MemoryEnvironment({} if run is None else {"SUSHI_DEVICES": run}),
            picker=self.picker, toolkits=InMemoryDeviceToolkits(**toolkits), setup=setup,
            folder_size=lambda folder: 8 << 30)

    def ask(self, *words: str, choose: bool = False) -> int:
        """Run the command with up to two words."""
        return self._chooser.devices(DevicesRequest(*words, choose=choose))

    def rows(self) -> list[list[str]]:
        """Return the rows of the last table."""
        return [call.args for call in self.console.calls if call.kind == "table"][-1][1]

    def said(self, kind: str) -> str:
        """Return every line of *kind* as one text."""
        return "\n".join(self.console.texts(kind))


def test_the_list_shows_what_a_program_gets():
    """Check every column, and that nothing is written and the drivers are asked once."""
    rig = _Rig()
    assert rig.ask() == 0
    assert rig.rows() == [
        ["", "NVIDIA GeForce RTX 3080", "card", "sm_86", "10 GB", "share", "automatic"],
        ["yes", "AMD Radeon(TM) RX 9060 XT", "card", "gfx1200", "16 GB", "share", "automatic"],
        ["", "AMD Radeon(TM) Graphics", "integrated", "gfx1036", "12 GB", "off", "automatic"],
        ["", "AMD Ryzen 5 7600X 6-Core Processor", "cpu", "", "", "share", "automatic"]]
    assert (rig.store.text, rig.source.asked, rig.said("warn")) == (None, 1, "")


def test_a_name_alone_lists_the_devices_it_fits():
    """Check that nothing else is in the table, and that an unknown name fails."""
    rig = _Rig()
    assert rig.ask("amd") == 0
    assert [row[1] for row in rig.rows()] == ["AMD Radeon(TM) RX 9060 XT", "AMD Radeon(TM) Graphics"]
    assert rig.ask("4090") == 1
    assert "4090" in rig.said("error")


@pytest.mark.parametrize(("words", "chosen"), [
    (("9060", "use"), ChosenDevice(RADEON, DeviceLevel.USE)),
    (("3080", "MAIN"), ChosenDevice(GEFORCE, None, True)),
    (("cpu", "off"), ChosenDevice(PROCESSOR, DeviceLevel.OFF)),
])
def test_a_setting_is_stored_and_shown(words, chosen):
    """Check the store and who set the level."""
    rig = _Rig()
    assert rig.ask(*words) == 0
    assert rig.store.read().devices == (chosen,)
    assert "memory" in rig.said("success")


def test_a_card_that_is_not_here_is_listed_with_its_choice():
    """Check the row of a card that was taken out and of an architecture alone."""
    rig = _Rig()
    rig.store.write(DeviceChoice((ChosenDevice(GEFORCE_TI, DeviceLevel.OFF),),
                                 (TargetArchitecture("amd", "gfx1103"),)))
    rig.ask()
    assert [[row[1], row[5], row[6]] for row in rig.rows()[4:]] == [
        ["NVIDIA GeForce RTX 3080 Ti", "off", "you; not in the machine"],
        ["gfx1103", "build", "you; not in the machine"]]


@pytest.mark.parametrize(("words", "compiles"), [
    (("9060", "off"), True), (("9060", "build"), False), (("cpu", "off"), False),
    (("gfx1103", "build"), True), (("integrated", "use"), True),
])
def test_a_change_that_compiles_kernels_again_says_so(words, compiles):
    """Check that a level above `build` costs no build, and the processor none at all."""
    rig = _Rig()
    assert rig.ask(*words) == 0
    assert ("compiles its kernels again" in rig.said("info")) is compiles


def test_turning_the_last_device_off_is_a_warning():
    """Check that the choice is kept all the same."""
    rig = _Rig()
    for name in ("nvidia", "amd", "cpu"):
        assert rig.ask(name, "off") == 0
    assert "No device computes" in rig.said("warn")


def test_auto_forgets_one_device_or_all():
    """Check both forms, and that `auto` takes no level."""
    rig = _Rig()
    rig.ask("9060", "use")
    rig.ask("3080", "use")
    assert rig.ask("9060", "auto") == 0
    assert [chosen.device for chosen in rig.store.read().devices] == [GEFORCE]
    assert rig.ask("auto") == 0
    assert rig.store.read() == DeviceChoice()
    assert rig.ask("auto", "off") == 1


def test_a_word_that_is_no_level_is_refused_before_anything_is_read():
    """Check that the message names the levels."""
    rig = _Rig()
    assert rig.ask("3080", "fast") == 1
    assert "off, build, use, share, main, auto" in rig.said("error")
    assert (rig.store.text, rig.source.asked) == (None, 0)


def test_a_choice_that_cannot_be_read_is_not_written_over():
    """Check that a change fails, the list warns, and `auto` starts over."""
    rig = _Rig("format_version 2\nwhat a newer program writes")
    assert rig.ask("3080", "off") == 1
    assert "sx devices auto" in rig.said("error")
    assert rig.store.text.startswith("format_version 2")
    assert rig.ask() == 0
    assert "is not used" in rig.said("warn")
    assert rig.ask("auto") == 0
    assert rig.store.read() == DeviceChoice()


def test_the_variable_of_the_command_is_shown_as_the_stronger_one():
    """Check the levels it gives, who set them, and the warning."""
    rig = _Rig("format_version 1", run="cpu")
    assert rig.ask() == 0
    assert [row[5] for row in rig.rows()] == ["off", "off", "off", "share"]
    assert {row[6] for row in rig.rows()} == {"SUSHI_DEVICES"}
    assert "SUSHI_DEVICES=cpu" in rig.said("warn")


def test_what_the_picker_answers_is_stored():
    """Check that the picker starts from the stored choice."""
    picked = DeviceChoice((ChosenDevice(RADEON, DeviceLevel.OFF),))
    rig = _Rig(picked=picked)
    assert rig.ask(choose=True) == 0
    assert rig.store.read() == picked
    assert rig.picker.asked == [(DESK, DeviceChoice())]


def test_a_person_who_leaves_the_picker_changes_nothing():
    """Check that no file is written."""
    rig = _Rig()
    assert rig.ask(choose=True) == 0
    assert rig.store.text is None
    assert "Nothing changed" in rig.said("info")


def test_a_toolkit_that_is_missing_is_named_with_the_command_that_installs_it():
    """Check that the list and a change say it, and that a maker at off needs none."""
    rig = _Rig(amd=MakerToolkit("ROCm", cost="a download of about 5 GB"))
    assert rig.ask() == 0
    assert ("Kernels for the GPUs of 'amd' need ROCm, which is not installed. `sx setup` installs "
            "it, a download of about 5 GB.") in rig.said("info")
    rig.console.calls.clear()
    assert rig.ask("9060", "off") == 0
    assert "ROCm" not in rig.said("info")


def test_a_program_that_installs_no_toolkit_names_no_command_of_its_own():
    """Check that nobody is sent to a setup that would install nothing."""
    rig = _Rig(setup="", amd=MakerToolkit("ROCm"))
    rig.ask("9060", "share")
    assert "The setup of a program that compiles such kernels installs it." in rig.said("info")


def test_a_toolkit_that_does_not_serve_the_cards_is_named_as_the_reason():
    """Check that a person who has one is told why another is installed."""
    rig = _Rig(amd=MakerToolkit("ROCm", unfit_folder=Path("old")))
    rig.ask("9060", "share")
    assert "need ROCm and not the one in old. `sx setup` installs it." in rig.said("info")


@pytest.mark.parametrize(("is_ours", "sized"), [(True, True), (False, False)],
                         ids=["a setup's own", "of the system"])
def test_a_toolkit_no_kernel_needs_any_more_stays_and_is_named(is_ours, sized):
    """Check that a size is given for a folder that holds the toolkit alone."""
    rig = _Rig(amd=MakerToolkit("ROCm", Path("rocm"), is_ours=is_ours))
    assert rig.ask("9060", "off") == 0
    said = rig.said("info")
    assert "No kernel needs ROCm any more. It stays in rocm" in said
    assert ("8.0 GiB" in said) is sized
