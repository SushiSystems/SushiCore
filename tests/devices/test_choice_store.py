# test_choice_store.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the stores of a choice."""

from __future__ import annotations

import pytest

from sushicore.devices import (
    ChoiceFormatError, ChoiceStore, ChosenDevice, DeviceChoice, DeviceLevel, DevicesError,
    FileChoiceStore,
)
from sushicore.devices.choice_store_memory import InMemoryChoiceStore

from .sample_devices import RADEON

K_CHOICE = DeviceChoice((ChosenDevice(RADEON, DeviceLevel.OFF),))


def _replaces_a_choice(store: ChoiceStore) -> None:
    """Read a person who never chose, then one choice, then the one that replaced it."""
    assert store.read() == DeviceChoice()
    store.write(K_CHOICE)
    assert store.read() == K_CHOICE
    store.write(DeviceChoice())
    assert store.read() == DeviceChoice()


@pytest.mark.medium
def test_a_file_store_keeps_the_last_choice(tmp_path):
    """Starts without the file and without its folder."""
    _replaces_a_choice(FileChoiceStore(tmp_path / "new folder" / "devices.txt"))


@pytest.mark.small
def test_a_store_in_memory_keeps_the_last_choice():
    """Behaves as the file store does."""
    _replaces_a_choice(InMemoryChoiceStore())


@pytest.mark.medium
def test_a_file_store_leaves_one_file(tmp_path):
    """Leaves no draft beside the file."""
    FileChoiceStore(tmp_path / "devices.txt").write(K_CHOICE)
    assert [path.name for path in tmp_path.iterdir()] == ["devices.txt"]


@pytest.mark.medium
def test_a_file_that_is_no_text_is_a_broken_choice(tmp_path):
    """Refuses bytes that are not UTF-8."""
    (tmp_path / "devices.txt").write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ChoiceFormatError):
        FileChoiceStore(tmp_path / "devices.txt").read()


@pytest.mark.medium
def test_a_folder_in_the_place_of_the_file_is_reported(tmp_path):
    """Names the path when the system refuses to read or write it."""
    (tmp_path / "devices.txt").mkdir()
    store = FileChoiceStore(tmp_path / "devices.txt")
    with pytest.raises(DevicesError, match=r"devices\.txt cannot be read"):
        store.read()
    with pytest.raises(DevicesError, match=r"devices\.txt cannot be written"):
        store.write(K_CHOICE)
