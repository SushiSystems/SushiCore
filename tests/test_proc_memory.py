# test_proc_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What the recording runner promises beyond the runner contract in test_proc.py."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.proc import K_TIMEOUT_EXIT_CODE
from sushicore.proc_memory import RecordedCommand, RecordingRunner


@pytest.fixture
def runner() -> RecordingRunner:
    return RecordingRunner(RecordingConsole())


@pytest.mark.small
def test_the_runner_records_each_command_with_its_folder_and_environment(runner):
    runner.run(["cmake", "--build", "."], Path("build"), {"A": "1"})
    assert runner.commands == [
        RecordedCommand(("cmake", "--build", "."), Path("build"), {"A": "1"}, False)]


@pytest.mark.small
def test_the_runner_records_a_command_given_no_environment_as_none(runner):
    runner.run(["ninja"], Path("."))
    assert runner.commands[0].env is None


@pytest.mark.small
def test_the_runner_records_a_drained_run_as_drained(runner):
    runner.run_drained(["ctest"], Path("."))
    assert runner.commands[0].drained is True


@pytest.mark.small
def test_the_runner_records_commands_in_the_order_they_ran(runner):
    runner.run(["first"], Path("."))
    runner.run_drained(["second"], Path("."))
    assert [command.argv[0] for command in runner.commands] == ["first", "second"]


@pytest.mark.small
def test_a_recorded_environment_does_not_follow_later_changes_to_the_dictionary(runner):
    env = {"A": "1"}
    runner.run(["tool"], Path("."), env)
    env["A"] = "2"
    assert runner.commands[0].env == {"A": "1"}


@pytest.mark.small
def test_the_runner_answers_scripted_results_in_the_order_scripted(runner):
    runner.script(4).script(0)
    assert [runner.run(["a"], Path(".")), runner.run(["b"], Path("."))] == [4, 0]


@pytest.mark.small
def test_a_command_with_no_script_left_exits_zero(runner):
    assert runner.run(["unscripted"], Path(".")) == 0


@pytest.mark.small
def test_a_plain_run_prints_none_of_the_scripted_lines():
    console = RecordingConsole()
    RecordingRunner(console).script(0, ("out",)).run(["tool"], Path("."))
    assert console.console.printed == []


@pytest.mark.small
def test_the_runner_records_a_capture_as_captured(runner):
    runner.capture(["git", "status"], Path("repo"))
    assert runner.commands == [
        RecordedCommand(("git", "status"), Path("repo"), None, drained=False, captured=True)]


@pytest.mark.small
def test_a_capture_returns_the_scripted_error_output(runner):
    runner.script(2, stderr="fatal: not a repository")
    assert runner.capture(["git", "status"])[2] == "fatal: not a repository"


@pytest.mark.small
def test_the_runner_records_the_timeout_a_capture_was_given(runner):
    runner.capture(["git", "status"], Path("repo"), timeout=5.0)
    assert runner.commands[0].timeout == 5.0


@pytest.mark.small
def test_a_scripted_timeout_answers_even_a_capture_given_no_timeout(runner):
    runner.script_timeout()
    assert runner.capture(["git", "fetch"])[0] == K_TIMEOUT_EXIT_CODE


@pytest.mark.small
def test_a_capture_records_the_input_text_it_was_given(runner):
    runner.capture(["git", "check-ignore"], input_text="a\0")
    assert runner.commands[0].input_text == "a\0"


@pytest.mark.small
def test_a_capture_of_a_command_line_string_records_it_as_one_word(runner):
    runner.capture('cmd /c call "x.bat" && set')
    assert runner.commands[0].argv == ('cmd /c call "x.bat" && set',)


@pytest.mark.small
def test_a_capture_of_a_missing_command_line_string_names_its_first_word(runner):
    runner.script_missing()
    _, _, stderr = runner.capture('cmd /c call "x.bat"')
    assert "'cmd'" in stderr


@pytest.mark.small
def test_a_byte_capture_returns_the_scripted_lines_as_bytes(runner):
    runner.script(0, ("one", "two"))
    assert runner.capture_bytes(["git", "ls-files"]) == (0, b"one\ntwo\n", b"")


@pytest.mark.small
def test_a_timed_run_records_its_timeout_and_a_scripted_timeout_answers_the_timeout_exit_code(runner):
    runner.script_timeout()
    assert runner.run(["tool"], Path("."), timeout=2.0) == K_TIMEOUT_EXIT_CODE
    assert runner.commands[0].timeout == 2.0


@pytest.mark.medium
def test_a_run_records_whether_it_was_given_a_stdin(runner, tmp_path):
    with (tmp_path / "answer").open("w+") as handle:
        runner.run(["sudo", "-v"], None, stdin=handle)
    runner.run(["sudo", "-v"], None)
    assert [command.stdin_given for command in runner.commands] == [True, False]
