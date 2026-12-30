# test_nvidia_tools_provider.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Settings name NVIDIA's tools, or have no word for them."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from sushicore.provision.config import ProvisionSettings
from sushicore.provision.toolchains.nvidia_tools import NvidiaTools
from sushicore.provision.toolchains.nvidia_tools_provider import (
    NvidiaToolsProvider, named_nvidia_tools)

pytestmark = pytest.mark.small


@dataclass
class NamingSettings(ProvisionSettings):
    """The settings of a module that can name the tools."""

    nvidia_tools: str = "/opt/cuda"


@pytest.mark.parametrize(("settings", "folder"), [
    (NamingSettings(), "/opt/cuda"), (NamingSettings(nvidia_tools=""), ""),
    (ProvisionSettings(), ""),
], ids=["named", "left empty", "without the setting"])
def test_the_folder_is_the_one_the_settings_name(settings, folder):
    """Check settings that name one, that leave it empty and that lack the word."""
    assert named_nvidia_tools(settings) == folder


def test_the_downloader_answers_the_contract():
    """Check that the installer and the stage can take it without knowing its class."""
    assert isinstance(NvidiaTools(), NvidiaToolsProvider)
