# test_machine_actions.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the replaceable machine calls of the install steps."""

from __future__ import annotations

import dataclasses

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.machine_actions import MachineActions, run_machine_command

from tests.devices.sample_devices import GEFORCE, shared

pytestmark = pytest.mark.small


def test_a_default_which_finds_nothing_for_a_name_no_machine_has():
    assert MachineActions().which("a-program-no-machine-has-0f3a") is None


def test_a_replaced_call_is_the_one_the_actions_hold():
    machine = shared(GEFORCE)
    actions = MachineActions(which=lambda name: f"/bin/{name}",
                             read_devices=lambda platform, warn: machine)
    assert (actions.which("cc"), actions.read_devices("linux", print)) == ("/bin/cc", machine)


def test_a_replacement_leaves_the_other_defaults_in_place():
    assert MachineActions(which=lambda name: None).run_command is MachineActions().run_command


def test_the_actions_are_frozen():
    with pytest.raises(dataclasses.FrozenInstanceError):
        MachineActions().which = lambda name: None


def test_the_actions_name_every_machine_call():
    assert [field.name for field in dataclasses.fields(MachineActions)] == [
        "refresh_path", "which", "find_vcvars", "run_command",
        "resolve_config", "install_oneapi", "read_devices", "read_processors",
    ]


def test_a_machine_command_returns_the_exit_code_the_runner_gives(recording_console):
    runner = RecordingRunner(RecordingConsole()).script(3)
    assert run_machine_command(["winget", "list"], runner, console=recording_console) == 3
    assert runner.commands[0].argv == ("winget", "list")
