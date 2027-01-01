# declared_names.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the names a source file declares, so that a name it only uses is never judged."""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

from sushicore.tools.checking.source_file import SourceFile, line_of

#: A comment or a string literal of the brace languages; blanked so its words declare nothing.
K_NOT_CODE = re.compile(
    r'//[^\n]*|/\*.*?\*/|R"(\w*)\(.*?\)\1"|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`|\'(?:\\.|[^\'\\\n]){1,8}\'',
    re.DOTALL,
)
K_CPP_TYPES = (
    r"\b(?:class|struct|union|concept|namespace|enum(?:\s+(?:class|struct))?)\s+"
    r"(?:\[\[[^\]]*\]\]\s*|alignas\s*\([^)]*\)\s*|[A-Z][A-Z0-9_]+\s+|\w+\s+(?=\w+(?:\s+final)?\s*[:{]))?((?:\w+::)*[A-Za-z_]\w*)(?!\w)(?!\s*[;*&>,)])",
    r"\busing\s+([A-Za-z_]\w*)\s*=",
    r"\btypename\s+([A-Za-z_]\w*)(?=\s*[,>=])",
)
K_DECLARATIONS: dict[str, tuple[str, ...]] = {
    "cpp": K_CPP_TYPES,
    "rust": (r"\b(?:struct|enum|trait|union|type|mod|fn)\s+([A-Za-z_]\w*)",),
    "typescript": (
        r"\b(?:class|interface|enum|namespace|function)\s+([A-Za-z_]\w*)",
        r"\btype\s+([A-Za-z_]\w*)(?=\s*[=<])",
        r"\b(?:const|let|var)\s+([A-Za-z_]\w*)",
        r"^\s*(?:public|private|protected|static)\s+(?:(?:static|readonly|async|override)\s+)*([A-Za-z_]\w*)\s*[(:=;?!<]",
    ),
    "csharp": (
        r"\b(?:class|struct|interface|enum|record|namespace)\s+((?:\w+\.)*[A-Za-z_]\w*)",
        r"^\s*(?:(?:public|private|protected|internal|static|readonly|const|sealed|virtual|abstract|async)\s+)+"
        r"(?!class\b|struct\b|interface\b|enum\b|record\b)[\w.<>\[\],?]+\s+([A-Za-z_]\w*)\s*[({;=]",
    ),
}
#: A comment of CMake, bracketed or to the end of its line.
K_CMAKE_COMMENT = re.compile(r"#\[(=*)\[.*?\]\1\]|#[^\n]*", re.DOTALL)
#: The name a CMake command declares; an imported target belongs to another project.
K_CMAKE_DECLARATION = re.compile(
    r"^[ \t]*(?:function|macro|set|option|add_library|add_executable|add_custom_target|project)\s*\(\s*"
    r"([A-Za-z_$][\w:.${}-]*)(?![^)]*\bIMPORTED\b)",
    re.MULTILINE | re.IGNORECASE,
)
#: A `${...}` part of a name, which another declaration spells.
K_CMAKE_REFERENCE = re.compile(r"\$\{[^{}]*\}")
K_CMAKE_LISTS = "CMakeLists.txt"
#: The head of a TypeScript interface or object type, up to its opening brace.
K_TS_SHAPE = re.compile(r"\binterface\s+\w+[^{;]*\{|\btype\s+\w+[^={;]*=\s*\{")
#: A field or a method of a shape, at the start of its line.
K_TS_MEMBER = re.compile(r"^[ \t]*(?:readonly\s+)?([A-Za-z_]\w*)\??\s*[:(<]", re.MULTILINE)
K_ENUM_BODY = re.compile(r"\benum\b[^;{()]*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}")
K_ENUMERATOR = re.compile(r"(?:^|,)\s*(?:\[\[[^\]]*\]\]\s*|#\[[^\]]*\]\s*)*([A-Za-z_]\w*)")
K_NESTED = re.compile(r"\([^()]*\)|\{[^{}]*\}")
K_LANGUAGES: dict[str, str] = {
    ".py": "python", ".hpp": "cpp", ".h": "cpp", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp",
    ".inl": "cpp", ".cmake": "cmake", ".rs": "rust", ".ts": "typescript", ".tsx": "typescript", ".cs": "csharp",
}


def language_of(path: Path) -> str | None:
    """Returns the language a file declares names in, or None for any other file."""
    return "cmake" if path.name == K_CMAKE_LISTS else K_LANGUAGES.get(path.suffix)


def declared_names(source: SourceFile) -> Iterator[tuple[str, int]]:
    """Yields each name the file declares with its line; a file of no known language declares none."""
    language = language_of(source.path)
    if language == "cmake":
        yield from _cmake_names(source.text)
    elif language == "python":
        yield from _python_names(source.text)
    elif language is not None and not source.path.name.endswith(".d.ts"):
        yield from _brace_names(language, source.text)


def _blank(match: re.Match[str]) -> str:
    """Returns the newlines of a match, so that later line numbers hold."""
    return "\n" * match.group(0).count("\n")


def _brace_names(language: str, text: str) -> Iterator[tuple[str, int]]:
    """Yields the declared names of a C++, Rust, TypeScript or C# text."""
    code = K_NOT_CODE.sub(_blank, text)
    for pattern in K_DECLARATIONS[language]:
        for match in re.finditer(pattern, code, re.MULTILINE):
            yield match.group(1), line_of(code, match.start(1))
    if language == "typescript":
        yield from _shape_members(code)
    for enum in K_ENUM_BODY.finditer(code):
        body = enum.group(1)
        flat = K_NESTED.sub(lambda match: " " * 0 + _blank(match), body)
        first = line_of(code, enum.start(1))
        for match in K_ENUMERATOR.finditer(flat):
            yield match.group(1), first + flat.count("\n", 0, match.start(1))


def _shape_members(code: str) -> Iterator[tuple[str, int]]:
    """Yields each member an interface or an object type declares, nested ones included."""
    for head in K_TS_SHAPE.finditer(code):
        depth, end = 1, head.end()
        while end < len(code) and depth:
            depth += {"{": 1, "}": -1}.get(code[end], 0)
            end += 1
        for member in K_TS_MEMBER.finditer(code, head.end(), end):
            yield member.group(1), line_of(code, member.start(1))


def _cmake_names(text: str) -> Iterator[tuple[str, int]]:
    """Yields each function, macro, variable, option, target and project a CMake text declares."""
    code = K_CMAKE_COMMENT.sub(_blank, text)
    for match in K_CMAKE_DECLARATION.finditer(code):
        name = K_CMAKE_REFERENCE.sub("_", match.group(1))
        yield name, line_of(code, match.start(1))


def _python_names(text: str) -> Iterator[tuple[str, int]]:
    """Yields each class, function, parameter, variable and own attribute a Python text declares."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node.name, node.lineno
        elif isinstance(node, ast.arg):
            yield node.arg, node.lineno
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            yield node.id, node.lineno
        elif (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)
              and isinstance(node.value, ast.Name) and node.value.id in ("self", "cls")):
            yield node.attr, node.lineno
        elif isinstance(node, ast.alias) and node.asname:
            yield node.asname, node.lineno
