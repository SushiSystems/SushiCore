# test_driver_settings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The settings file of sushisycl++ takes the tools a machine has and keeps what a person named."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.toolchains.driver_settings import (
    K_DRIVER_SETTINGS, DriverSettingsError, fill_driver_settings, named_driver_paths,
    read_driver_setting)

from .sushisycl_fakes import K_SETTINGS, plant_package

pytestmark = pytest.mark.medium


def test_an_empty_setting_takes_the_path_and_the_rest_stays(tmp_path):
    """Check the whole text, comments, line ends and other settings included."""
    root = plant_package(tmp_path)
    fill_driver_settings(root, {"front_end": Path("/home/a b/clang++")})
    written = (root / K_DRIVER_SETTINGS).read_bytes().decode()
    assert written == K_SETTINGS.replace("front_end = ''", "front_end = '/home/a b/clang++'")


def test_a_setting_that_names_a_path_keeps_it(tmp_path):
    """Check that a person's own toolkit is not written over."""
    root = plant_package(tmp_path, K_SETTINGS.replace("nvidia_tools = ''", "nvidia_tools = '/cuda'"))
    fill_driver_settings(root, {"nvidia_tools": Path("/fetched")})
    assert read_driver_setting(root, "nvidia_tools") == "/cuda"


def test_only_the_settings_that_name_a_tool_are_listed(tmp_path):
    """Check that an upgrade carries the named tools and never the plugins of the old package."""
    root = plant_package(tmp_path, K_SETTINGS.replace("amd_tools = ''", "amd_tools = '/rocm'"))
    assert named_driver_paths(root) == {"amd_tools": Path("/rocm")}


def test_a_setting_the_file_lacks_is_named(tmp_path):
    """Check that a package of another format is not half written."""
    root = plant_package(tmp_path, "format_version = 1\n")
    with pytest.raises(DriverSettingsError, match="front_end"):
        fill_driver_settings(root, {"front_end": Path("/clang++")})


def test_a_path_with_a_quote_is_refused(tmp_path):
    """Check that a path the format cannot hold does not break the file."""
    root = plant_package(tmp_path)
    with pytest.raises(DriverSettingsError, match="quote"):
        fill_driver_settings(root, {"front_end": Path("/it's/clang++")})
    assert (root / K_DRIVER_SETTINGS).read_text(encoding="utf-8") == K_SETTINGS
