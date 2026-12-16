# test_sushi_fetch.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the step that fetches pinned Sushi libraries, in a layout holding only a consumer."""

from __future__ import annotations

import stat

import pytest

from sushicore.deps_fragment import read
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.git_client_memory import InMemoryGitClient
from sushicore.provision.install_context import InstallContext
from sushicore.provision.step_result import StepResult
from sushicore.provision.sushi_fetch import FetchSushiSourcesStep
from sushicore.provision.sushi_sources import SourceKind, fetched_dir, resolve

from .sushi_fakes import K_OTHER, K_PINNED, pinned_git, write_fragment

pytestmark = pytest.mark.medium


@pytest.fixture
def consumer(tmp_path, provision_home, monkeypatch):
    """Return a scratch layout holding only a consumer whose fragment pins sushilog v1.0.0."""
    monkeypatch.delenv("SUSHILOG_DIR", raising=False)
    root = tmp_path / "layout" / "sushiruntime"
    write_fragment(root, {"sushilog": "v1.0.0"})
    return root


def _step(root, git, console):
    """Return the fetch step over *root*'s own pins."""
    pins = read(root / "cli" / "sushistack.deps.toml").pins
    return FetchSushiSourcesStep(root, pins, git, console=console)


def _ctx():
    """Return a context for a real run."""
    return InstallContext(cfg=ProvisionSettings(platform="linux"))


def test_a_missing_library_is_fetched_and_then_resolves_as_fetched(consumer, recording_console):
    """Check that the step clones the pinned tag and resolution then reports fetched."""
    git = pinned_git()

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.OK

    url, tag, destination, _ = git.calls[0]
    assert (url, tag) == ("https://github.com/sushisystems/sushilog.git", "v1.0.0")
    found = resolve(consumer, "sushilog", "v1.0.0")
    assert found.kind is SourceKind.FETCHED and found.path == destination


def test_a_sibling_wins_and_the_step_is_skipped(consumer, recording_console):
    """Check that a sibling checkout is used and nothing is cloned."""
    (consumer.parent / "sushilog").mkdir()
    git = pinned_git()

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.SKIPPED

    assert git.calls == []
    assert resolve(consumer, "sushilog", "v1.0.0").kind is SourceKind.SIBLING


def test_the_directory_variable_wins(consumer, recording_console, monkeypatch, tmp_path):
    """Check that SUSHILOG_DIR is used before a sibling and nothing is cloned."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (consumer.parent / "sushilog").mkdir()
    monkeypatch.setenv("SUSHILOG_DIR", str(elsewhere))
    git = pinned_git()

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.SKIPPED

    found = resolve(consumer, "sushilog", "v1.0.0")
    assert found.kind is SourceKind.DIRECTORY and found.path == elsewhere.resolve()
    assert git.calls == []


def test_a_commit_off_the_pin_fails_and_leaves_no_folder(consumer, recording_console):
    """Check that a clone whose HEAD is not the pin is removed and the step fails."""
    git = pinned_git(K_OTHER)

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.FAILED

    destination = git.calls[0][2]
    assert not destination.exists()
    assert resolve(consumer, "sushilog", "v1.0.0") is None
    errors = [args[0] for name, args in recording_console.calls if name == "error"]
    assert any(K_OTHER in e and K_PINNED in e for e in errors)


def _clone_with_a_read_only_pack(destination):
    """Write what git leaves in a clone: a pack file it marks read-only."""
    folder = destination / ".git" / "objects" / "pack"
    folder.mkdir(parents=True)
    pack = folder / "pack-0.pack"
    pack.write_bytes(b"0")
    pack.chmod(stat.S_IREAD)


def test_a_commit_off_the_pin_leaves_no_folder_when_git_marked_its_files_read_only(
        consumer, recording_console):
    """Check that a refused clone is removed whole, its read-only pack files included."""
    git = InMemoryGitClient(commit=K_OTHER, materialize=_clone_with_a_read_only_pack)

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.FAILED

    assert not git.calls[0][2].exists()


def test_a_leftover_clone_with_read_only_files_is_replaced(consumer, recording_console):
    """Check that a folder an earlier run left behind does not stop the next fetch."""
    _clone_with_a_read_only_pack(fetched_dir("sushilog", "v1.0.0"))
    git = pinned_git()

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.OK


def test_a_failed_clone_names_the_url_the_tag_and_the_directory_variable(
        consumer, recording_console):
    """Check that an offline clone fails with one message saying how to hand over a checkout."""
    git = pinned_git(clones=False)

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.FAILED

    errors = [args[0] for name, args in recording_console.calls if name == "error"]
    assert len(errors) == 1
    message = errors[0]
    for part in ("sushilog", "v1.0.0", "https://github.com/sushisystems/sushilog.git",
                 "SUSHILOG_DIR"):
        assert part in message
    assert not git.calls[0][2].exists()


def test_a_dry_run_keeps_an_existing_fetched_folder(consumer, recording_console):
    """Check that a dry run clones nothing over a fetched folder and leaves it in place."""
    folder = fetched_dir("sushilog", "v1.0.0")
    folder.mkdir(parents=True)
    git = pinned_git()

    _step(consumer, git,
          recording_console).run(InstallContext(cfg=ProvisionSettings(platform="linux"),
                                                dry_run=True))

    assert folder.is_dir()


def test_a_fetched_copy_at_the_pin_is_not_cloned_again(consumer, recording_console):
    """Check that the step is skipped when the folder already holds the pinned commit."""
    git = pinned_git()
    _step(consumer, git, recording_console).run(_ctx())

    assert _step(consumer, git, recording_console).run(_ctx()) is StepResult.SKIPPED
    assert len(git.calls) == 1
