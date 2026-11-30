# test_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the error a release manifest reports."""

import pytest

from sushicore.errors import SushiCoreError
from sushicore.release_manifest.errors import ReleaseManifestError

pytestmark = pytest.mark.small


def test_a_release_manifest_error_is_a_sushicore_error():
    assert issubclass(ReleaseManifestError, SushiCoreError)
