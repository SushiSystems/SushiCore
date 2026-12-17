# app_window.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Opens an HTML file in a window of its own."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import webbrowser
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Protocol, final


K_WINDOWS_BROWSERS = (
    ("ProgramFiles", "Google/Chrome/Application/chrome.exe"),
    ("ProgramFiles(x86)", "Google/Chrome/Application/chrome.exe"),
    ("LOCALAPPDATA", "Google/Chrome/Application/chrome.exe"),
    ("ProgramFiles(x86)", "Microsoft/Edge/Application/msedge.exe"),
    ("ProgramFiles", "Microsoft/Edge/Application/msedge.exe"),
)
K_MAC_BROWSERS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
)
K_PATH_BROWSERS = ("google-chrome", "chromium", "chromium-browser", "microsoft-edge")


class Window(Protocol):
    """Shows one HTML file to the person at the machine."""

    def open(self, page: Path) -> None:
        """Shows *page* and returns without waiting for it to be closed."""
        ...


@final
class AppWindow:
    """Uses the app mode of a Chromium browser when one is installed, else the default browser."""

    def __init__(
        self,
        *,
        environment: Mapping[str, str] = os.environ,
        platform: str = sys.platform,
        exists: Callable[[str], bool] = os.path.isfile,
        which: Callable[[str], str | None] = shutil.which,
        spawn: Callable[[Sequence[str]], object] = subprocess.Popen,
        fallback: Callable[[str], object] = webbrowser.open,
    ) -> None:
        """Keeps what the window asks the machine; tests pass their own."""
        self._environment = environment
        self._platform = platform
        self._exists = exists
        self._which = which
        self._spawn = spawn
        self._fallback = fallback

    def open(self, page: Path) -> None:
        """Shows *page* and returns without waiting for it to be closed."""
        address = page.resolve().as_uri()
        browser = self._chromium()
        if browser is None:
            self._fallback(address)
        else:
            self._spawn([browser, f"--app={address}"])

    def _chromium(self) -> str | None:
        """Returns the path of an installed Chromium browser, or None."""
        if self._platform == "win32":
            candidates = [
                os.path.join(self._environment[variable], relative)
                for variable, relative in K_WINDOWS_BROWSERS
                if variable in self._environment
            ]
        elif self._platform == "darwin":
            candidates = list(K_MAC_BROWSERS)
        else:
            candidates = [found for name in K_PATH_BROWSERS if (found := self._which(name))]
        return next((path for path in candidates if self._exists(path)), None)
