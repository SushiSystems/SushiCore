# test_linux.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What the Linux probe plan records in the local config."""

from __future__ import annotations

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.probe_plans.linux import LinuxProbePlan


@pytest.mark.small
def test_linux_records_no_tool_path():
    """Check that the package manager's PATH is left to name the build tools."""
    assert LinuxProbePlan().resolve_local_config(ProvisionSettings(platform="linux")) == {}
