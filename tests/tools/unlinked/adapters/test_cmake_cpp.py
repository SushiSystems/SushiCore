# test_cmake_cpp.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests CmakeCppAdapter public headers, CMake GLOB extraction and variable-glob guards."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.cmake_cpp import CmakeCppAdapter
from sushicore.tools.unlinked.model import FileEntry


class CmakeCppAdapterTest(unittest.TestCase):
    """Covers C++ public header roots and static vs dynamic CMake GLOB handling."""

    K_TEST_SIZE = "small"

    def test_public_header_is_root_and_internal_header_is_not(self) -> None:
        adapter = CmakeCppAdapter()
        pub = FileEntry(0, "modules/core/foo/include/Foo/bar.hpp", Path("/r/p"), False)
        priv = FileEntry(1, "modules/core/foo/source/detail.hpp", Path("/r/q"), False)
        self.assertTrue(adapter.is_root(pub, frozenset()))
        self.assertFalse(adapter.is_root(priv, frozenset()))

    def test_extracts_static_glob_and_marks_variable_glob_opaque(self) -> None:
        adapter = CmakeCppAdapter()
        cmake = FileEntry(0, "modules/core/CMakeLists.txt", Path("/r/CMakeLists.txt"), False)
        globs = adapter.extract_globs(cmake, 'file(GLOB SRCS "${CMAKE_CURRENT_SOURCE_DIR}/source/*.cpp")\n')
        self.assertEqual([(g.base_dir, g.pattern) for g in globs], [("modules/core", "source/*.cpp")])
        opaque = adapter.opaque_dirs(cmake, 'file(GLOB SRCS "${MY_DIR}/*.cpp")\n')
        self.assertEqual(opaque, ("modules/core",))


if __name__ == "__main__":
    unittest.main()
