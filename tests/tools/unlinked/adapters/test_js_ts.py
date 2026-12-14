# test_js_ts.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests JsTsAdapter framework routes, index barrel aliases and public URL aliases."""

from __future__ import annotations

import unittest
from pathlib import Path

from sushicore.tools.unlinked.adapters.js_ts import JsTsAdapter
from sushicore.tools.unlinked.model import FileEntry


class JsTsAdapterTest(unittest.TestCase):
    """Covers Next.js/Vite roots and barrel/public path aliasing."""

    K_TEST_SIZE = "small"

    def test_next_routes_and_configs_are_roots(self) -> None:
        adapter = JsTsAdapter()
        for rel in ("src/app/blog/page.tsx", "next.config.mjs", "src/types/env.d.ts"):
            entry = FileEntry(0, rel, Path("/r") / rel, False)
            self.assertTrue(adapter.is_root(entry, frozenset({rel})))

    def test_index_and_public_aliases_are_emitted(self) -> None:
        adapter = JsTsAdapter()
        barrel = FileEntry(0, "src/components/Button/index.tsx", Path("/r/b"), False)
        asset = FileEntry(1, "public/images/hero.svg", Path("/r/a"), True)
        self.assertEqual(adapter.aliases_of(barrel, ""), (("src/components/Button/index.tsx", "Button"),))
        self.assertEqual(adapter.aliases_of(asset, None), (("public/images/hero.svg", "images/hero.svg"),))


if __name__ == "__main__":
    unittest.main()
