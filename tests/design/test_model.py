# test_model.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the frame of a topic: reading it, writing a new one and replacing its parts."""

from __future__ import annotations

import pytest

from sushicore.design.model import (
    Phase,
    misplaced_phases,
    next_phase_id,
    open_status,
    parse_topic,
    render_topic,
    replace_field,
    replace_phases,
    replace_status,
    split_phase_reference,
)

pytestmark = pytest.mark.small

K_DOCUMENT = """# Atmosphere

**Status:** Open — phases 1, 2 to be verified
**About:** The air.
**Modules:** `modules/atmosphere`, `modules/clouds`

## Problem

The sky is flat.

## Solution

None.

## Literature review

None.

## Design

```
## Not a section
```

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | Scatter | built |
| 2 | Clouds | planned |

<!-- work:begin -->
<!-- work:end -->

## Open questions

None.
"""


def test_parse_reads_the_title_and_the_open_status():
    """The title and the status line are read."""
    document = parse_topic(K_DOCUMENT)
    assert (document.title, document.is_open()) == ("Atmosphere", True)


def test_parse_reads_the_modules_line():
    """The Modules line gives the module paths without their code marks."""
    assert parse_topic(K_DOCUMENT).modules() == ["modules/atmosphere", "modules/clouds"]


def test_parse_leaves_a_heading_inside_a_fence_out_of_the_sections():
    """A heading inside a fenced block is not a section."""
    names = [name for _, name in parse_topic(K_DOCUMENT).sections]
    assert names == ["Problem", "Solution", "Literature review", "Design", "Phases", "Open questions"]


def test_parse_reads_the_phase_rows():
    """Each row of the phase table is a phase with its state."""
    assert [(p.ident, p.state) for p in parse_topic(K_DOCUMENT).phases] == [("1", "built"), ("2", "planned")]


def test_modules_none_is_an_empty_list():
    """`none` names no module."""
    assert parse_topic("# T\n\n**Status:** Open — x\n**Modules:** none\n").modules() == []


def test_a_missing_modules_line_is_none():
    """A topic with no Modules line is told apart from `none`."""
    assert parse_topic("# T\n\n**Status:** Open — x\n").modules() is None


def test_render_writes_the_six_sections():
    """A new topic carries the six sections, in order, and nothing else."""
    document = parse_topic(render_topic("Atmosphere", "The air.", ["modules/atmosphere"], []))
    assert [name for _, name in document.sections] == [
        "Problem", "Solution", "Literature review", "Design", "Phases", "Open questions"]


def test_render_writes_the_modules_line_and_the_empty_status():
    """A new topic names its modules and has no phase planned."""
    document = parse_topic(render_topic("Atmosphere", "The air.", ["modules/atmosphere"], []))
    assert (document.modules(), document.status) == (["modules/atmosphere"], "**Status:** Open — no phase planned yet")


def test_replace_phases_rewrites_the_table_and_keeps_the_generated_block():
    """Only the table changes; the generated block stays."""
    phases = [Phase("1", "Scatter", "built"), Phase("2", "Clouds", "built")]
    text = replace_phases(K_DOCUMENT, phases)
    assert ("| 2 | Clouds | built |" in text, "<!-- work:begin -->" in text, text.count("| Id | Phase | State |")) == (True, True, 1)


def test_replace_phases_keeps_the_prose():
    """The prose around the table is not lost."""
    text = replace_phases(K_DOCUMENT, [Phase("1", "Scatter", "built")])
    assert "The sky is flat." in text and "## Open questions\n\nNone." in text


def test_replace_phases_fills_a_section_that_said_none():
    """`None.` gives way to the first table."""
    text = render_topic("T", "x", [], [])
    assert "| 1 | Start | planned |" in replace_phases(text, [Phase("1", "Start", "planned")])


def test_replace_status_rewrites_the_status_line():
    """The status line is rewritten in place."""
    assert "**Status:** Shipped — 2026-10-28" in replace_status(K_DOCUMENT, "Shipped — 2026-10-28")


def test_replace_field_rewrites_a_metadata_line():
    """A metadata line is rewritten in place."""
    text = replace_field(K_DOCUMENT, "Modules", "`modules/atmosphere`")
    assert parse_topic(text).modules() == ["modules/atmosphere"]


def test_open_status_names_a_built_phase_as_still_to_be_verified():
    """A built phase is not proven, so the topic stays open on it; a verified one is closed."""
    phases = [Phase("1", "Scatter", "verified"), Phase("2", "Clouds", "built"), Phase("3", "Rain", "withdrawn")]
    assert open_status(phases) == "Open — phases 2 to be verified"


def test_open_status_writes_three_consecutive_phases_as_a_range():
    """Runs of three or more read `first-last`; shorter runs stay a list."""
    phases = [Phase(str(n), "Step", "planned") for n in (1, 2, 3, 4)] + [Phase("5", "Step", "verified"),
              Phase("6", "Step", "built"), Phase("7", "Step", "planned")]
    assert open_status(phases) == "Open — phases 1-4, 6, 7 to be verified"


def test_open_status_keeps_a_misplaced_phase_id_as_written():
    """An id the format check would refuse still shows, so the status never hides a phase."""
    phases = [Phase("1", "Step", "planned"), Phase("2", "Step", "planned"), Phase("2a", "Step", "built"),
              Phase("3", "Step", "planned")]
    assert open_status(phases) == "Open — phases 1, 2, 2a, 3 to be verified"


def test_next_phase_id_is_one_more_than_the_phases_before_it():
    """Phase ids are the integers 1, 2, 3 in table order."""
    assert (next_phase_id([]), next_phase_id([Phase("1", "Scatter", "planned")])) == ("1", "2")


def test_misplaced_phases_names_a_letter_id_and_a_gap_with_their_places():
    """An id other than its place in the table is out of place."""
    phases = [Phase("1", "a", "planned"), Phase("A2", "b", "planned"), Phase("4", "c", "planned")]
    assert [(phase.ident, place) for phase, place in misplaced_phases(phases)] == [("A2", "2"), ("4", "3")]


@pytest.mark.parametrize(("item", "expected"), [
    ("ATMOSPHERE 3", ("ATMOSPHERE", "3")),
    ("ATMOSPHERE phase 3", ("ATMOSPHERE", "3")),
    ("ATMOSPHERE", ("ATMOSPHERE", "")),
    ("ATMOSPHERE#A1", None),
])
def test_split_phase_reference_reads_a_topic_and_its_number(item, expected):
    """A reference is `TOPIC <n>`, the word `phase` allowed between; a `#` form is none."""
    assert split_phase_reference(item) == expected
