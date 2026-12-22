# test_record_reminder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which backlog entries and design topics changed files leave as they were."""

from __future__ import annotations

import datetime
import tempfile
import unittest
from pathlib import Path

from sushicore.backlog import Entry
from sushicore.design import TopicResolver
from sushicore.tools.hooks.record_reminder import (RecordsError, entry_reminders, read_reminders,
                                                  reminder_lines, topic_reminders, work_folder_reminders)

K_ENTRY = Entry("B-7", "P2", "open", "Split the reader", "the reader is split", "", "`source/a`", "",
                datetime.date(2026, 1, 1))
K_TOPIC = "# Reading\n\n**Status:** Open — planned\n**About:** How input is read\n**Modules:** `source/a`\n"
K_AREA = (
    "# General\n\n"
    "| ID | Pri | State | Title | Done when | Blocked by | Source | Origin | Opened |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
    "| B-7 | P2 | open | Split the reader | the reader is split |  | `source/a` |  | 2026-01-01 |\n"
)


def _records(reminders: list[str]) -> list[str]:
    """Returns the record each line names."""
    return [line.removeprefix("design ").split(" ")[0].rstrip(":") for line in reminders]


class EntryRemindersTest(unittest.TestCase):
    """Covers which open entries a change touches."""

    K_TEST_SIZE = "small"

    def test_entry_reminders_name_an_entry_whose_source_holds_a_changed_file(self) -> None:
        reminders = entry_reminders([K_ENTRY], ["source/a/reader.py"])
        self.assertEqual(_records(reminders), ["B-7"])
        self.assertIn("python -m sushicore.backlog close B-7", reminders[0])

    def test_entry_reminders_skip_an_entry_whose_source_holds_nothing_changed(self) -> None:
        self.assertEqual(entry_reminders([K_ENTRY], ["source/ab/reader.py"]), [])


class TopicRemindersTest(unittest.TestCase):
    """Covers which design topics a change touches without writing to them."""

    K_TEST_SIZE = "small"

    def setUp(self) -> None:
        self.resolver = TopicResolver({"source/a": ["READING"]}, frozenset({"READING"}), "docs/design")

    def test_topic_reminders_name_the_owner_of_a_changed_file(self) -> None:
        self.assertEqual(_records(topic_reminders(self.resolver, ["source/a/reader.py"])), ["READING"])

    def test_topic_reminders_skip_a_topic_whose_page_changed_too(self) -> None:
        changed = ["source/a/reader.py", "docs/design/READING/README.md"]
        self.assertEqual(topic_reminders(self.resolver, changed), [])

    def test_topic_reminders_skip_a_change_of_a_module_page_alone(self) -> None:
        self.assertEqual(topic_reminders(self.resolver, ["source/a/README.md"]), [])

    def test_topic_reminders_skip_a_file_no_topic_owns(self) -> None:
        self.assertEqual(topic_reminders(self.resolver, ["source/b/writer.py"]), [])


class ReminderLinesTest(unittest.TestCase):
    """Covers the lines printed."""

    K_TEST_SIZE = "small"

    def test_reminder_lines_are_empty_without_reminders(self) -> None:
        self.assertEqual(reminder_lines([]), [])

    def test_reminder_lines_indent_each_reminder(self) -> None:
        self.assertEqual(reminder_lines(["B-7 line"]), ["  B-7 line"])


class ReadRemindersTest(unittest.TestCase):
    """Covers reading the records of a repository on disk."""

    K_TEST_SIZE = "medium"

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def _write(self, name: str, text: str) -> None:
        """Writes a file below the repository, with its folders."""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_read_reminders_name_the_entry_and_the_topic_of_a_changed_file(self) -> None:
        self._write("docs/backlog/backlog.toml", '[backlog]\nareas = ["GENERAL"]\n')
        self._write("docs/backlog/GENERAL.md", K_AREA)
        self._write("docs/design/READING/README.md", K_TOPIC)
        self.assertEqual(_records(read_reminders(self.root, ["source/a/reader.py"])), ["B-7", "READING"])

    def test_read_reminders_skip_a_backlog_the_commands_do_not_write(self) -> None:
        self._write("docs/backlog/GENERAL.md", "- a note\n")
        self.assertEqual(read_reminders(self.root, ["source/a/reader.py"]), [])

    def test_read_reminders_report_an_area_file_out_of_shape(self) -> None:
        self._write("docs/backlog/backlog.toml", '[backlog]\nareas = ["GENERAL"]\n')
        self._write("docs/backlog/GENERAL.md", K_AREA + "| B-8 |\n")
        with self.assertRaises(RecordsError):
            read_reminders(self.root, ["source/a/reader.py"])


class WorkFolderRemindersTest(unittest.TestCase):
    """Covers the files of a work folder that belong in a design topic or nowhere."""

    K_TEST_SIZE = "small"

    def test_work_folder_reminders_name_a_spec_written_while_no_topic_changed(self) -> None:
        spec = "docs/agent/2026_12_01_WORK/SPEC.md"
        self.assertEqual(_records(work_folder_reminders([spec])), [spec])

    def test_work_folder_reminders_accept_a_spec_written_with_its_topic(self) -> None:
        changed = ["docs/agent/2026_12_01_WORK/SPEC.md", "docs/design/READING/README.md"]
        self.assertEqual(work_folder_reminders(changed), [])

    def test_work_folder_reminders_accept_the_report_of_an_open_folder(self) -> None:
        self.assertEqual(work_folder_reminders(["docs/agent/2026_12_01_WORK/REPORT.md"]), [])

    def test_work_folder_reminders_name_any_file_of_a_new_folder(self) -> None:
        plan = "docs/agent/2026_12_23_WORK/PLAN.md"
        self.assertEqual(_records(work_folder_reminders([plan, "docs/design/READING/README.md"])), [plan])


if __name__ == "__main__":
    unittest.main()
