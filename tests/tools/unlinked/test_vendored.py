# test_vendored.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that the vendored folder names still answer under their former module."""

from __future__ import annotations

import unittest

from sushicore import vendored_paths
from sushicore.tools.unlinked import vendored


class FormerVendoredTest(unittest.TestCase):
    """Covers the names that moved."""

    K_TEST_SIZE = "small"

    def test_each_moved_name_is_the_object_of_the_new_module(self) -> None:
        for name in ("K_VENDORED_SEGMENTS", "is_vendored_path"):
            with self.assertWarnsRegex(DeprecationWarning, "sushicore.vendored_paths"):
                found = getattr(vendored, name)
            self.assertIs(found, getattr(vendored_paths, name))


if __name__ == "__main__":
    unittest.main()
