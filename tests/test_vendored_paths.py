# test_vendored_paths.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the vendored folder segment match."""

from __future__ import annotations

import pytest

from sushicore.vendored_paths import is_vendored_path


pytestmark = pytest.mark.small


@pytest.mark.parametrize(("path", "is_vendored"), [
    ("third_party/a.c", True), ("vendor/a.c", True), ("external/a.c", True),
    ("Assets/ThirdParty/a.cs", True), ("Assets/Thirdparty/a.cs", True),
    ("Assets/third-party/a.cs", True),
    ("src/vendors/a.c", False), ("src/external_api/a.c", False), ("src/vendor", False),
    ("src/a.c", False),
])
def test_a_path_is_vendored_by_a_whole_folder_name(path, is_vendored):
    """Matches a folder in any case and at any depth, never a similar name or a file."""
    assert is_vendored_path(path) is is_vendored
