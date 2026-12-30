# test_rust_units.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which files of a Rust crate need a test file of their own."""

from __future__ import annotations

import unittest
from collections.abc import Mapping
from pathlib import Path

from sushicore.tools.testing.rust_units import reachable_files

K_CRATE = Path("modules/kernel/frames/source")
K_FUNCTION = "pub struct A;\nimpl A {\n    pub fn new() -> Self {\n        A\n    }\n}\n"


def reached(files: Mapping[str, str]) -> list[str]:
    """Returns the files of a crate that a test can reach, below its source folder and sorted."""
    sources = {K_CRATE / name: text for name, text in files.items()}
    return sorted(path.relative_to(K_CRATE).as_posix() for path in reachable_files(sources))


class PublicTest(unittest.TestCase):
    """Covers what makes a file public to the crate's tests."""

    K_TEST_SIZE = "small"

    def test_a_file_the_root_exports_from_is_reached_and_a_private_one_is_not(self) -> None:
        self.assertEqual(reached({
            "lib.rs": "mod frame;\nmod wire;\n\npub use frame::{A, K_SIZE};\n",
            "frame.rs": K_FUNCTION, "wire.rs": K_FUNCTION,
        }), ["frame.rs"])

    def test_a_crate_wide_export_is_private(self) -> None:
        self.assertEqual(reached({
            "lib.rs": "pub(crate) mod frame;\nmod wire;\npub(crate) use wire::A;\n// pub use wire::A;\n",
            "frame.rs": K_FUNCTION, "wire.rs": K_FUNCTION,
        }), [])

    def test_a_public_module_is_reached_with_the_public_ones_below_it(self) -> None:
        self.assertEqual(reached({
            "lib.rs": "pub mod boot;\nmod trap;\npub use self::trap::A;\n",
            "boot.rs": "mod entry;\nmod layout;\npub use entry::A;\n",
            "boot/entry.rs": K_FUNCTION, "boot/layout.rs": K_FUNCTION,
            "trap/mod.rs": "pub mod frame;\n", "trap/frame.rs": K_FUNCTION,
        }), ["boot/entry.rs", "trap/frame.rs"])

    def test_a_program_has_no_public_surface_so_every_module_is_reached(self) -> None:
        self.assertEqual(reached({
            "main.rs": "mod report;\n\nfn main() {}\n",
            "report.rs": "mod lines;\n" + K_FUNCTION, "report/lines.rs": K_FUNCTION,
        }), ["report.rs", "report/lines.rs"])


class PromiseTest(unittest.TestCase):
    """Covers which public files hold nothing that runs."""

    K_TEST_SIZE = "small"

    def test_a_file_without_a_function_body_promises_nothing_at_run_time(self) -> None:
        declared = {
            "error.rs": "pub enum A {\n    Full,\n}\n",
            "port.rs": "pub trait A {\n    fn read(&self, at: [[u8; 2]; 4]) -> u8;\n}\n",
        }
        root = "mod error;\nmod port;\npub use error::A;\npub use port::A;\n"
        self.assertEqual(reached({"lib.rs": root, **declared}), [])

    def test_a_body_counts_behind_an_array_and_a_where_clause(self) -> None:
        text = "pub fn sum<T>(all: [[u64; 2]; 4]) -> [u64; 2]\nwhere\n    T: Copy,\n{\n    all[0]\n}\n"
        self.assertEqual(reached({"lib.rs": "mod sum;\npub use sum::sum;\n", "sum.rs": text}), ["sum.rs"])


if __name__ == "__main__":
    unittest.main()
