# test_protocols.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that concrete sources and adapters satisfy the unlinked protocols."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters import default_adapters
from sushicore.tools.unlinked.git_source import GitFileSource
from sushicore.tools.unlinked.protocols import EcosystemAdapter, FileSource


class ProtocolsTest(unittest.TestCase):
    """Verifies protocol conformance of built-in FileSource and EcosystemAdapter types."""

    K_TEST_SIZE = "small"

    def test_git_file_source_provides_file_source_methods(self) -> None:
        source: FileSource = GitFileSource(Path("."))
        self.assertTrue(callable(source.list_paths))
        self.assertTrue(callable(source.iter_chunks))
        self.assertTrue(callable(source.read_small_text))

    def test_default_adapters_provide_adapter_methods(self) -> None:
        adapters: tuple[EcosystemAdapter, ...] = default_adapters()
        self.assertEqual(len(adapters), 6)
        self.assertTrue(all(callable(adapter.detect) for adapter in adapters))


if __name__ == "__main__":
    unittest.main()
