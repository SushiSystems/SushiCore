# test_redactor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that names of a person and of a computer leave a text."""

from __future__ import annotations

import getpass
from pathlib import Path

import pytest

from sushicore.hardware_report.collect.redactor import Redactor, machine_redactor

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("text", "cleaned"), [
    (r"open C:\Users\ada\x.bin", r"open <home>\x.bin"),
    ("open c:/users/ADA/x.bin", "open <home>/x.bin"),
    ("ada on TOWER", "<user> on <computer>"),
    ("the adapter of canada", "the adapter of canada"),
])
def test_a_private_text_is_replaced_as_a_whole_word(text, cleaned):
    """Replaces whatever the case and the slashes, and leaves longer words alone."""
    redactor = Redactor({"ada": "<user>", r"C:\Users\ada": "<home>", "tower": "<computer>"})
    assert redactor.clean(text) == cleaned


def test_a_name_of_two_letters_is_replaced_and_the_words_that_hold_it_stay():
    """Hides a short name as any other; an account without a name hides nothing."""
    redactor = Redactor({"al": "<user>", "": "<computer>"})
    assert redactor.clean("al ran the final kernel") == "<user> ran the final kernel"


def test_the_redactor_of_a_machine_hides_the_suite_and_the_home(monkeypatch):
    """Covers the two folders a program is most likely to print."""
    monkeypatch.setattr(getpass, "getuser", lambda: "ada")
    monkeypatch.setattr(Path, "home", lambda: Path("/people/ada"))
    clean = machine_redactor(Path("/kits/one")).clean
    assert clean("/kits/one/bin and /people/ada/x") == "<suite>/bin and <home>/x"


def test_a_home_at_the_root_of_the_drive_leaves_every_path_as_it_is(monkeypatch):
    """Covers a container, whose account has the root folder as its home."""
    monkeypatch.setattr(getpass, "getuser", lambda: "ada")
    monkeypatch.setattr(Path, "home", lambda: Path("/"))
    assert machine_redactor(Path("/kits/one")).clean("open /usr/lib/x.so") == "open /usr/lib/x.so"
