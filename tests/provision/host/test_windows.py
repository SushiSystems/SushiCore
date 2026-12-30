# test_windows.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the Windows host."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.proc_memory import RecordingRunner
from sushicore.provision.host import WindowsHost
from sushicore.provision.host.windows import extended_length


@pytest.mark.small
def test_the_windows_host_states_its_conventions():
    """Check the compiler name, index key, prefix search, Visual Studio and registry answers."""
    host = WindowsHost()

    assert (host.nvcc_name, host.cuda_platform_key) == ("nvcc.exe", "windows-x86_64")
    assert (host.searches_system_prefixes, host.hosts_visual_studio,
            host.keeps_environment_in_registry) == (False, True, True)


@pytest.mark.small
@pytest.mark.skipif(os.name != "nt", reason="the extended-length prefix is a Windows path form")
def test_the_windows_host_prefixes_a_path_once():
    """Check that the extended-length prefix is added to a path once, and never doubled."""
    host = WindowsHost()
    once = host.long_path(Path("a"))

    assert str(once).startswith("\\" * 2 + "?" + "\\")
    assert host.long_path(once) == once


@pytest.mark.small
def test_a_path_on_a_network_share_gets_the_prefix_of_shares():
    """Check the extended-length form of a share, whose two leading separators go."""
    assert extended_length(r"\\server\share\tree") == r"\\?\UNC\server\share\tree"
    assert extended_length(r"D:\tree") == r"\\?\D:\tree"


def _runner() -> RecordingRunner:
    """Return a runner that records commands and starts no process."""
    return RecordingRunner(RecordingConsole())


@pytest.mark.small
def test_a_video_controller_query_that_times_out_is_recorded(caplog):
    """Check that a PowerShell query that times out yields no adapters and one warning."""
    with caplog.at_level("WARNING", logger="sushicore.provision"):
        assert WindowsHost().display_adapters(_runner().script_timeout()) == ""
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert len(warnings) == 1
    assert "timed out" in warnings[0]


@pytest.mark.small
def test_the_video_controller_names_come_back_in_lower_case():
    """Check that the PowerShell output is lower-cased."""
    assert WindowsHost().display_adapters(_runner().script(0, ("NVIDIA GeForce",))) == (
        "nvidia geforce\n")


@pytest.mark.small
def test_the_names_of_the_controllers_stay_as_they_are_written():
    """Check that a name for a person keeps its capitals."""
    assert WindowsHost().display_adapter_names(_runner().script(0, ("NVIDIA GeForce",))) == (
        "NVIDIA GeForce\n")


@pytest.mark.medium
@pytest.mark.skipif(os.name != "nt", reason="the name is in the Windows registry")
def test_the_registry_names_the_processor():
    """Check that this machine's processor has a name without spaces around it."""
    name = WindowsHost().processor_name()
    assert name and name == name.strip()
