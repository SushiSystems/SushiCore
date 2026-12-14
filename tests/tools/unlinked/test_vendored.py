# test_vendored.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the vendored folder segment match."""

from __future__ import annotations

import unittest

from sushicore.tools.unlinked.vendored import is_vendored_path


class VendoredTest(unittest.TestCase):
    """Covers case-insensitive directory segment matching."""

    K_TEST_SIZE = "small"

    def test_vendored_segments_match_in_any_case_and_depth(self) -> None:
        for rel in (
            "third_party/a.c", "vendor/a.c", "external/a.c",
            "Assets/ThirdParty/a.cs", "Assets/Thirdparty/a.cs", "Assets/third-party/a.cs",
        ):
            self.assertTrue(is_vendored_path(rel), rel)

    def test_similar_names_and_file_names_do_not_match(self) -> None:
        for rel in ("src/vendors/a.c", "src/external_api/a.c", "src/vendor", "src/a.c"):
            self.assertFalse(is_vendored_path(rel), rel)


if __name__ == "__main__":
    unittest.main()
