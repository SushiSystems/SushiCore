# test_processor_driver_layout.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what an unpacked driver says of itself."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.provision.processor_driver_layout import ProcessorDriver

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("threads", "expected"), [
    ("bin/tbb12.dll", ["bin"]), ("tbb/tbb12.dll", ["bin", "tbb"]),
], ids=["one folder", "two folders"])
def test_the_folders_of_a_driver_are_named_once(threads, expected):
    """Names the folder of the driver first."""
    root = Path("driver")
    driver = ProcessorDriver(root, root / "bin" / "intelocl64.dll", root / threads)
    assert driver.folders() == tuple(str(root / name) for name in expected)
