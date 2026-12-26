# test_devices_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that ``devices`` hands its words to the service and returns its code."""

from __future__ import annotations

import pytest
import typer
from typer.testing import CliRunner

from sushicore.command_surface import DevicesRequest, register_devices_command
from sushicore.devices.device_setting import K_SETTINGS

pytestmark = pytest.mark.small


class _Service:
    """Records each request and answers a fixed code."""

    def __init__(self, code: int = 0) -> None:
        """Answer *code*."""
        self.requests: list[DevicesRequest] = []
        self._code = code

    def devices(self, request: DevicesRequest) -> int:
        """Record *request* and return the code."""
        self.requests.append(request)
        return self._code


def _run(service: _Service, *arguments: str):
    """Run ``devices`` with *arguments* on an application that holds a second command."""
    app = typer.Typer()
    register_devices_command(app, service, program="sx")
    app.command("other")(lambda: None)
    return CliRunner().invoke(app, ["devices", *arguments])


@pytest.mark.parametrize(("arguments", "asked"), [
    ((), (None, None, False)), (("3080",), ("3080", None, False)),
    (("rtx 3080", "main"), ("rtx 3080", "main", False)), (("--choose",), (None, None, True)),
])
def test_the_words_are_handed_over(arguments, asked):
    """Check the request of each form."""
    service = _Service()
    assert _run(service, *arguments).exit_code == 0
    assert [(r.name, r.setting, r.choose) for r in service.requests] == [asked]


def test_the_code_of_the_service_is_the_code_of_the_command():
    """Check that a refused name fails the command."""
    assert _run(_Service(1), "nine", "off").exit_code == 1


def test_the_help_names_the_words_the_chooser_takes():
    """Check that no level is missing from the help."""
    shown = _run(_Service(), "--help").output
    assert all(word in shown for word in K_SETTINGS)
