# test_sushi_unity_build.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What sushi_unity_tests() batches in a real configure."""

import pytest


@pytest.mark.medium
def test_a_skipped_source_stays_out_of_every_batch(configure):
    done = configure("basic", "-DBASIC_UNITY=ON")

    assert done.code == 0, done.output
    batches = [path.read_text(encoding="utf-8") for path in done.tree.rglob("unity_*.cxx")]
    assert any("probe.cpp" in batch for batch in batches), done.output
    assert not any("suites_sized.cpp" in batch for batch in batches), batches
