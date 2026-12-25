# test_toolchain_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that ``toolchain`` hands its argument to the service and returns its code."""

from __future__ import annotations

import pytest
import typer
from typer.testing import CliRunner

from sushicore.command_surface import ToolchainRequest, register_toolchain_command

pytestmark = pytest.mark.small


class _Service:
    """Records each request and answers a fixed code."""

    def __init__(self, code: int = 0) -> None:
        """Answer *code*."""
        self.requests: list[ToolchainRequest] = []
        self._code = code

    def toolchain(self, request: ToolchainRequest) -> int:
        """Record *request* and return the code."""
        self.requests.append(request)
        return self._code


def _run(service: _Service, *arguments: str):
    """Run ``toolchain`` with *arguments* on an application that holds a second command."""
    app = typer.Typer()
    register_toolchain_command(app, service, program="sx", names=("one", "two"))
    app.command("other")(lambda: None)
    return CliRunner().invoke(app, ["toolchain", *arguments])


@pytest.mark.parametrize("arguments, name", [((), None), (("two",), "two")])
def test_the_name_is_handed_over_and_none_asks_for_the_list(arguments, name):
    """Check the request of both forms."""
    service = _Service()
    assert _run(service, *arguments).exit_code == 0
    assert [request.name for request in service.requests] == [name]


def test_the_code_of_the_service_is_the_code_of_the_command():
    """Check that a refused name fails the command."""
    assert _run(_Service(1), "nine").exit_code == 1


def test_the_help_lists_the_toolchains():
    """Check that a user reads the names without running the list."""
    assert "one | two" in _run(_Service(), "--help").output
