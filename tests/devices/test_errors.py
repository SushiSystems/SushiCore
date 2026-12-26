# test_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that one handler catches what the package raises."""

from __future__ import annotations

import pytest

from sushicore.devices import (
    AmbiguousDeviceError, ChoiceFormatError, DevicesError, UnknownDeviceError, UnknownVersionError,
)
from sushicore.errors import SushiCoreError

pytestmark = pytest.mark.small


@pytest.mark.parametrize("error", [
    AmbiguousDeviceError, ChoiceFormatError, UnknownDeviceError, UnknownVersionError,
])
def test_every_error_is_one_of_the_package(error):
    """Lets a command print each of them as one line."""
    assert issubclass(error, DevicesError)
    assert issubclass(error, SushiCoreError)


def test_a_newer_version_is_a_choice_that_cannot_be_read():
    """Lets the reader of a selection handle both the same way."""
    assert issubclass(UnknownVersionError, ChoiceFormatError)
