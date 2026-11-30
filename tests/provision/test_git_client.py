# test_git_client.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the git client, with git replaced by recorded processes."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.git_client import GitClient, IGitClient
from sushicore.provision.head_reading import HeadReading
from sushicore.provision.head_state import HeadState
from sushicore.provision.git_client_memory import InMemoryGitClient



@pytest.mark.small
def test_clone_tag_runs_a_shallow_single_tag_clone(recording_console):
    """Check that the clone asks git for the tag only, at depth one."""
    runner = RecordingRunner(RecordingConsole())

    GitClient(runner=runner, console=recording_console).clone_tag("https://x/y.git", "v1.0.0",
                                                                  Path("y"), False)

    assert [command.argv for command in runner.commands] == [
        ("git", "clone", "--depth", "1", "--branch", "v1.0.0", "--single-branch",
         "https://x/y.git", "y")]


@pytest.mark.small
def test_clone_tag_reports_a_failed_clone(recording_console):
    """Check that a nonzero exit is a failed clone."""
    client = GitClient(runner=RecordingRunner(RecordingConsole()).script(128),
                       console=recording_console)
    assert not client.clone_tag("https://x/y.git", "v1.0.0", Path("y"), False)


@pytest.mark.small
def test_head_reads_the_commit_git_prints_in_lower_case(recording_console):
    """Check that head asks git for HEAD in the checkout and lower-cases the answer."""
    runner = RecordingRunner(RecordingConsole()).script(0, ("ABCDEF",))

    assert GitClient(runner=runner, console=recording_console).head(Path("repo")) == "abcdef"
    assert runner.commands[0].argv == ("git", "-C", "repo", "rev-parse", "HEAD")


@pytest.mark.small
def test_head_is_empty_when_git_exits_nonzero(recording_console):
    """Check that a failed rev-parse gives ''."""
    client = GitClient(runner=RecordingRunner(RecordingConsole()).script(128, stderr="fatal"),
                       console=recording_console)
    assert client.head(Path("repo")) == ""


@pytest.mark.small
def test_read_head_names_an_ownership_refusal_untrusted(recording_console):
    """Check that git's refusal of a checkout another user owns reads as untrusted."""
    refusal = ("fatal: detected dubious ownership in repository at 'D:/ws/repo'\n"
               "To add an exception for this directory, call:\n"
               "\tgit config --global --add safe.directory D:/ws/repo")
    client = GitClient(runner=RecordingRunner(RecordingConsole()).script(128, stderr=refusal),
                       console=recording_console)

    reading = client.read_head(Path("repo"))

    assert reading == HeadReading(
        HeadState.UNTRUSTED,
        message="fatal: detected dubious ownership in repository at 'D:/ws/repo'")


@pytest.mark.small
def test_read_head_names_any_other_failure_unreadable(recording_console):
    """Check that a failure naming no trust setting reads as unreadable with git's first line."""
    runner = RecordingRunner(RecordingConsole()).script(128, stderr="fatal: not a git repository\n")
    client = GitClient(runner=runner, console=recording_console)

    assert client.read_head(Path("repo")) == HeadReading(
        HeadState.UNREADABLE, message="fatal: not a git repository")


K_TAG = "v1.0.0"


@dataclass
class GitWorld:
    """A git client under test, a repository it can clone and a folder to clone into."""

    client: IGitClient
    url: str
    commit: str
    destination: Path
    elsewhere: Path


def _git(folder: Path, *arguments: str) -> str:
    """Run git in *folder* as a throwaway author and return its output."""
    done = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", *arguments],
        cwd=folder, check=True, capture_output=True, text=True)
    return done.stdout.strip()


class GitClientContract:
    """The promises every :class:`IGitClient` keeps; a subclass supplies the world."""

    def test_a_known_tag_clones(self, world):
        assert world.client.clone_tag(world.url, K_TAG, world.destination, False) is True

    def test_the_head_of_a_clone_is_the_commit_of_its_tag(self, world):
        world.client.clone_tag(world.url, K_TAG, world.destination, False)
        assert world.client.head(world.destination) == world.commit

    def test_an_unknown_tag_does_not_clone(self, world):
        assert world.client.clone_tag(world.url, "v9.9.9", world.destination, False) is False

    def test_an_unknown_tag_leaves_no_checkout(self, world):
        world.client.clone_tag(world.url, "v9.9.9", world.destination, False)
        assert world.client.head(world.destination) == ""

    def test_a_dry_run_clone_leaves_no_checkout(self, world):
        world.client.clone_tag(world.url, K_TAG, world.destination, True)
        assert world.client.head(world.destination) == ""

    def test_a_folder_that_is_no_checkout_has_an_empty_head(self, world):
        assert world.client.head(world.elsewhere) == ""


@pytest.mark.small
class TestInMemoryGitClientKeepsTheGitClientContract(GitClientContract):
    """The in-memory client, which runs no git."""

    @pytest.fixture
    def world(self):
        url, commit = "https://example.invalid/lib.git", "ab" * 20
        return GitWorld(InMemoryGitClient({(url, K_TAG): commit}), url, commit,
                        Path("clone"), Path("elsewhere"))


@pytest.mark.medium
class TestGitClientKeepsTheGitClientContract(GitClientContract):
    """The git on PATH, cloning a repository made in the test's folder."""

    @pytest.fixture
    def world(self, tmp_path, recording_console):
        source = tmp_path / "source"
        source.mkdir()
        _git(source, "init", "-q")
        (source / "file.txt").write_text("content", encoding="utf-8")
        _git(source, "add", "file.txt")
        _git(source, "commit", "-q", "-m", "first")
        _git(source, "tag", K_TAG)
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        head = _git(source, "rev-parse", "HEAD")
        return GitWorld(GitClient(console=recording_console), source.as_uri(), head,
                        tmp_path / "clone", elsewhere)


@pytest.mark.medium
def test_head_of_a_real_checkout_is_a_lower_case_commit(tmp_path, recording_console):
    """Check that head gives the 40 lower-case hex digits of the checkout's commit."""
    _git(tmp_path, "init", "-q")
    (tmp_path / "file.txt").write_text("content", encoding="utf-8")
    _git(tmp_path, "add", "file.txt")
    _git(tmp_path, "commit", "-q", "-m", "first")
    assert GitClient(console=recording_console).head(tmp_path) == _git(tmp_path, "rev-parse",
                                                                       "HEAD").lower()


@pytest.mark.medium
def test_head_is_empty_when_git_is_missing(tmp_path, recording_console):
    """Check that an executable that cannot start gives ''."""
    assert GitClient(git="sushi-no-such-git", console=recording_console).head(tmp_path) == ""


@pytest.mark.small
def test_checkout_commit_fetches_the_hash_and_checks_out_detached(recording_console):
    """Check that the fetch names the full hash at depth one and the checkout is detached."""
    runner = RecordingRunner(RecordingConsole())

    assert GitClient(runner=runner, console=recording_console).checkout_commit(
        "https://x/y.git", "ab" * 20, Path("y"), False)

    assert [command.argv for command in runner.commands] == [
        ("git", "init", "y"),
        ("git", "-C", "y", "remote", "add", "origin", "https://x/y.git"),
        ("git", "-C", "y", "fetch", "--depth", "1", "origin", "ab" * 20),
        ("git", "-C", "y", "checkout", "--detach", "FETCH_HEAD")]


@pytest.mark.small
def test_checkout_commit_without_shallow_fetches_the_history(recording_console):
    """Check that a full fetch leaves the depth flag out."""
    runner = RecordingRunner(RecordingConsole())

    GitClient(runner=runner, console=recording_console).checkout_commit(
        "https://x/y.git", "ab" * 20, Path("y"), False, shallow=False)

    assert "--depth" not in runner.commands[2].argv


@pytest.mark.small
def test_checkout_commit_stops_at_the_first_failing_step(recording_console):
    """Check that a failed fetch is a failed checkout and runs no checkout."""
    runner = RecordingRunner(RecordingConsole()).script(0).script(0).script(128)

    assert not GitClient(runner=runner, console=recording_console).checkout_commit(
        "https://x/y.git", "ab" * 20, Path("y"), False)
    assert len(runner.commands) == 3
