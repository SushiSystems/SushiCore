# test_git_trust_check.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the doctor check that git trusts a module's checkout."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.check_state import State
from sushicore.provision.git_client_memory import InMemoryGitClient
from sushicore.provision.git_trust_check import git_trust_check, trust_fix

pytestmark = pytest.mark.medium

K_HEAD = "0123456789abcdef0123456789abcdef01234567"


def test_trust_fix_names_the_checkout_with_forward_slashes(tmp_path):
    """Check that the command adds the resolved checkout to safe.directory."""
    assert trust_fix(tmp_path) == (
        f"git config --global --add safe.directory {tmp_path.resolve().as_posix()}")


def test_a_checkout_git_reads_passes(tmp_path):
    """Check that a checkout whose HEAD git reads passes."""
    git = InMemoryGitClient(heads={tmp_path: K_HEAD})
    assert git_trust_check(tmp_path, git).run().state is State.OK


def test_a_checkout_git_refuses_fails_with_the_trust_command(tmp_path):
    """Check that a checkout another user owns fails and gives the command that lifts it."""
    git = InMemoryGitClient(heads={tmp_path: K_HEAD}, untrusted=[tmp_path])
    result = git_trust_check(tmp_path, git).run()
    assert result.state is State.FAIL and result.fix == trust_fix(tmp_path)


def test_a_folder_with_no_head_is_skipped(tmp_path):
    """Check that a folder git reads no HEAD in is skipped, since it need not be a checkout."""
    assert git_trust_check(Path(tmp_path), InMemoryGitClient()).run().state is State.SKIP
