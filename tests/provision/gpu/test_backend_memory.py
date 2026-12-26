# test_backend_memory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What the in-memory toolkit locator promises beyond the locator contract in test_backend.py."""

from __future__ import annotations

import pathlib
from types import SimpleNamespace

import pytest

from sushicore.provision.gpu.backend import ToolkitInstall
from sushicore.provision.gpu.backend_memory import InMemoryToolkitLocator

pytestmark = pytest.mark.small

_CFG = SimpleNamespace(platform="linux")


def test_a_locator_with_no_install_finds_none():
    assert InMemoryToolkitLocator().locate(_CFG) is None


def test_provision_returns_the_outcome_the_locator_was_built_with(recording_console):
    assert InMemoryToolkitLocator(provisioned=False).provision(_CFG, dry_run=False,
                                                               console=recording_console) is False


def test_provision_records_the_configuration_and_the_dry_run_flag(recording_console):
    locator = InMemoryToolkitLocator(ToolkitInstall(pathlib.Path("/t"), None))
    locator.provision(_CFG, dry_run=True, console=recording_console)
    assert locator.provisioned_with == [(_CFG, True)]


def test_locate_records_each_configuration_it_was_asked_about():
    locator = InMemoryToolkitLocator()
    locator.locate(_CFG)
    assert locator.located == [_CFG]


def test_a_locator_told_to_fail_raises_on_locate_and_records_the_call():
    locator = InMemoryToolkitLocator(fail_with=OSError("disk unreadable"))

    with pytest.raises(OSError):
        locator.locate(_CFG)

    assert locator.located == [_CFG]


@pytest.mark.parametrize("is_fitting", [True, False])
def test_a_locator_finds_its_install_for_architectures_when_it_fits(is_fitting):
    """Check that an install that does not fit is still found by ``locate``."""
    install = ToolkitInstall(pathlib.Path("/t"), None)
    locator = InMemoryToolkitLocator(install, is_fitting=is_fitting)
    assert locator.locate_for(_CFG, ("a",)) == (install if is_fitting else None)
    assert locator.locate(_CFG) == install
