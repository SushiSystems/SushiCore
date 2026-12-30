# driver_settings.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads and fills in the paths of ``sushisycl.toml``, which ``sushisycl++`` finds its tools by."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path

from sushicore.errors import SushiCoreError

#: The file, below the folder SushiSYCL is installed in.
K_DRIVER_SETTINGS = Path("bin") / "sushisycl.toml"

#: The settings that name a compiler or a vendor's tools, which a release leaves empty.
K_TOOL_SETTINGS = ("front_end", "nvidia_tools", "amd_tools")

#: One setting: its name, then its path in single quotes, which SushiSYCL takes as they stand.
_K_LINE = "^{name} = '([^'\n]*)'$"


class DriverSettingsError(SushiCoreError, ValueError):
    """Reports a settings file without a setting, or a path the file cannot hold."""


def named_driver_paths(root: Path) -> dict[str, Path]:
    """Return the settings of the package at *root* that name a path, with their paths.

    Raises:
        DriverSettingsError: The file lacks a setting.
        OSError: The file could not be read.
    """
    text = _read(root)
    named = {name: _find(text, name).group(1) for name in K_TOOL_SETTINGS}
    return {name: Path(path) for name, path in named.items() if path}


def read_driver_setting(root: Path, name: str) -> str:
    """Return the path the setting *name* holds in the package at *root*; '' when it is empty.

    Raises:
        DriverSettingsError: The file has no such setting.
        OSError: The file could not be read.
    """
    return _find(_read(root), name).group(1)


def fill_driver_settings(root: Path, paths: Mapping[str, Path]) -> None:
    """Write each of *paths* under its setting in the package at *root*, where that is empty.

    A setting that names a path keeps it, and a file with nothing to fill in is not written.

    Raises:
        DriverSettingsError: The file has no such setting, or a path holds a single quote.
        OSError: The file could not be read or written.
    """
    before = text = _read(root)
    for name, path in paths.items():
        found = _find(text, name)
        if found.group(1):
            continue
        if "'" in str(path):
            raise DriverSettingsError(f"{K_DRIVER_SETTINGS} holds no path with a quote: {path}")
        text = f"{text[:found.start(1)]}{path.as_posix()}{text[found.end(1):]}"
    if text == before:
        return
    target = root / K_DRIVER_SETTINGS
    written = target.with_name(target.name + ".new")
    written.write_text(text, encoding="utf-8", newline="\n")
    os.replace(written, target)


def _read(root: Path) -> str:
    """Return the text of the settings file of the package at *root*."""
    return (root / K_DRIVER_SETTINGS).read_text(encoding="utf-8")


def _find(text: str, name: str) -> re.Match[str]:
    """Return the line of the setting *name* in *text*, its path as the first group."""
    found = re.search(_K_LINE.format(name=re.escape(name)), text, re.MULTILINE)
    if found is None:
        raise DriverSettingsError(f"{K_DRIVER_SETTINGS} has no setting {name}")
    return found
