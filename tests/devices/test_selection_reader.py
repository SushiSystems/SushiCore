# test_selection_reader.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests where a selection comes from, and the levels of every sample machine.

The reader in SushiRuntime is tested on the same samples.
"""

from __future__ import annotations

from importlib.resources import files

import pytest

from sushicore.devices import SelectionReader, UnknownDeviceError, read_choice
from sushicore.devices.choice_store_memory import InMemoryChoiceStore
from sushicore.devices.device_source_memory import InMemoryDeviceSource
from sushicore.environment_memory import MemoryEnvironment

from .sample_devices import DESK, GEFORCE

pytestmark = pytest.mark.small

K_SAMPLES = sorted((item for item in (files("sushicore.devices") / "samples").iterdir()
                    if item.name.endswith(".txt")), key=lambda item: item.name)


def _reader(stored: str | None = None, run: str | None = None, warnings: list[str] | None = None):
    """Return a reader of the desk machine with *stored* and *run* as its two choices."""
    return SelectionReader(InMemoryDeviceSource(*DESK), InMemoryChoiceStore(stored),
                           MemoryEnvironment({} if run is None else {"SUSHI_DEVICES": run}),
                           [].append if warnings is None else warnings.append)


def test_a_broken_choice_is_named_and_not_used():
    """Says where the choice is and what is wrong, and gives the levels of the automatic rule."""
    warnings: list[str] = []
    selection = _reader("nonsense", warnings=warnings).read()
    assert selection == _reader().read()
    assert len(warnings) == 1
    assert "memory" in warnings[0] and "line 1" in warnings[0]


@pytest.mark.parametrize("run", ["", " , ", None])
def test_an_empty_variable_says_nothing(run):
    """Reads the stored choice."""
    assert _reader("format_version 1", run).read() == _reader().read()


def test_the_stored_choice_is_not_read_when_the_run_has_its_own():
    """Gives no warning about a file that does not count."""
    warnings: list[str] = []
    assert _reader("nonsense", "3080", warnings).read().main() is GEFORCE
    assert not warnings


def _sections(text: str) -> dict[str, str]:
    """Return each section of a sample by the word after its ``==``."""
    found = (part.partition("\n") for part in text.split("== ")[1:])
    return {name.strip(): body for name, _, body in found}


def _answer(sample: dict[str, str]) -> list[str]:
    """Return what the reader makes of a sample, spelled as its last section is."""
    machine = read_choice("format_version 1\n" + sample["machine"]).devices
    warnings: list[str] = []
    reader = SelectionReader(
        InMemoryDeviceSource(*(entry.device for entry in machine)),
        InMemoryChoiceStore(sample.get("choice")),
        MemoryEnvironment({"SUSHI_DEVICES": sample["run"]} if "run" in sample else {}),
        warnings.append)
    try:
        selection = reader.read()
    except UnknownDeviceError:
        return ["error unknown_device"]
    levels = [" ".join(filter(None, (s.level.value, "main" if s.is_main else "", s.device.name)))
              for s in selection.devices]
    return [*["warning" for _ in warnings], *levels,
            *(f"target {target.maker} {target.name}" for target in selection.targets)]


@pytest.mark.parametrize("sample", K_SAMPLES, ids=lambda item: item.name.removesuffix(".txt"))
def test_the_devices_get_the_expected_levels(sample):
    """Reads the machine, the choice and the run of a sample and compares every level."""
    sections = _sections(sample.read_text(encoding="utf-8"))
    assert _answer(sections) == sections["expected"].splitlines()


def test_the_samples_are_in_the_package():
    """Fails when the samples are not installed, since each of them is a test above."""
    assert len(K_SAMPLES) >= 16
