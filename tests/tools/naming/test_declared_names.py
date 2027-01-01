# test_declared_names.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which names a file declares."""

from __future__ import annotations

import unittest

import pytest
from pathlib import Path

from sushicore.tools.checking.source_file import SourceFile
from sushicore.tools.naming.declared_names import declared_names


def _names(file: str, text: str) -> set[str]:
    return {name for name, _ in declared_names(SourceFile(Path(file), text))}


pytestmark = pytest.mark.small


class DeclaredNamesTest(unittest.TestCase):
    def test_cpp_declarations_not_uses(self) -> None:
        text = ("class SushiAPI BodyId final {};\nstruct VkThingId;\n// class CommentId\n"
                'auto s = "class TextId";\nenum class Kind : int { HttpOne = (1), Two };\n'
                "using JobId = int;\nstruct VkThingId* p = device.getElementById();\n")
        self.assertEqual({"BodyId", "Kind", "HttpOne", "Two", "JobId"}, _names("a.hpp", text))

    def test_rust_types_variants_and_functions(self) -> None:
        text = "pub struct HttpServer;\nenum Kind { JsonBody(u8), Other }\nfn read_id() {}\n"
        self.assertEqual({"HttpServer", "Kind", "JsonBody", "Other", "read_id"}, _names("a.rs", text))

    def test_typescript_declarations_and_shape_members(self) -> None:
        text = ("import { type Sql } from 'p';\ninterface Reply {\n  readonly userId: string;\n}\n"
                "const apiUrl = x.getElementById('a');\n")
        self.assertEqual({"Reply", "userId", "apiUrl"}, _names("a.ts", text))

    def test_csharp_types_and_members(self) -> None:
        text = "public sealed class UiPanel\n{\n    public int BodyId { get; set; }\n}\n"
        self.assertEqual({"UiPanel", "BodyId"}, _names("a.cs", text))

    def test_cmake_declarations_not_uses(self) -> None:
        text = ("function(sushiGpuSetup x)\nset(SushiSyclDir ${OtherApi})\n# set(CommentId 1)\n"
                "add_library(Vulkan::Api UNKNOWN IMPORTED)\nadd_executable(${PROJECT}HttpTool a.cpp)\n"
                "target_link_libraries(x PRIVATE GTest::JsonThing)\n")
        for file in ("CMakeLists.txt", "a.cmake"):
            with self.subTest(file):
                self.assertEqual({"sushiGpuSetup", "SushiSyclDir", "_HttpTool"}, _names(file, text))

    def test_python_declarations_not_uses(self) -> None:
        text = "class HttpThing:\n    def run(self, bodyId):\n        self.apiUrl = other.getId\n"
        self.assertEqual({"HttpThing", "run", "self", "bodyId", "apiUrl"}, _names("a.py", text))
