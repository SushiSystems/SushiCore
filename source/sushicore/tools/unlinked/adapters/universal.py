# universal.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies repository-wide roots and generic glob extraction for every stack."""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule, PythonPrivateDef
from sushicore.tools.unlinked.vendored import is_vendored_path

K_ROOT_FILES = frozenset({
    "README.md", "LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE", "NOTICE.md",
    "AGENTS.md", "CLAUDE.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md",
    "CODE_OF_CONDUCT.md", "Makefile", "Dockerfile", "CMakeLists.txt", "CMakePresets.json",
    "CMakeUserPresets.json", "pyproject.toml", "package.json", "package-lock.json",
    "pnpm-lock.yaml", "yarn.lock", "Cargo.toml", "Cargo.lock", "sushi-module.toml",
    "Doxyfile", "mkdocs.yml", "justfile", "conanfile.txt", "vcpkg.json", "flake.nix",
    "flake.lock", "requirements.txt",
})
K_ROOT_PREFIXES = (
    ".github/", ".vscode/", ".claude/", ".devcontainer/",
    "docs/archive/", "docs/agent/", "docs/backlog/", "docs/design/",
    "tools/hooks/",
)
K_ROOT_EXACT = frozenset({
    "docs/README.md", "docs/CONTRIBUTING.md", "docs/DOCUMENTATION_STYLE_GUIDE.md",
    "docs/publish.toml", "docs/.docs_truth_allow", "docs/reference/CHANGELOG.md",
    "tools/settings.py", "tools/known_findings.toml", "tools/README.md",
})
K_ANY_DIR_ROOT_NAMES = frozenset({
    "README.md", "LICENSE", "NOTICE.md", ".gitignore", ".gitkeep", ".gitattributes", ".editorconfig",
    "CLAUDE.md", "AGENTS.md",
})
K_DOC_TEMPLATE_RE = re.compile(r"`([A-Za-z0-9_./-]*<[A-Za-z0-9_-]+>[A-Za-z0-9_./-]*\.[A-Za-z][A-Za-z0-9]{0,7})`")
K_ANGLE_RE = re.compile(r"<[A-Za-z0-9_-]+>")
K_FSTRING_RE = re.compile(r"""f["']([A-Za-z0-9_./-]*\{[^}]+\}[A-Za-z0-9_./-]*\.[A-Za-z][A-Za-z0-9]{0,7})["']""")
K_PLACEHOLDER_RE = re.compile(r"\{[^}]+\}")


def _is_specific_pattern(pattern: str) -> bool:
    """Reports whether a glob pattern has a concrete prefix or stem affix rather than a bare extension."""
    if not pattern or pattern in ("*", "**", "*.*"):
        return False
    name = pattern.rsplit("/", 1)[-1]
    stem = name.rsplit(".", 1)[0] if "." in name else name
    return bool(stem.replace("*", "").replace("/", ""))


@final
class UniversalAdapter:
    """Identifies cross-ecosystem roots, history, tooling entry points and specific file templates."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports True because universal rules apply to every repository."""
        return True

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether the file is a universal root, history or tooling entry point."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        if "/" not in rel and (rel in K_ROOT_FILES or rel.startswith(".")):
            return True
        if posix.name in K_ANY_DIR_ROOT_NAMES:
            return True
        if rel in K_ROOT_EXACT or rel.startswith(K_ROOT_PREFIXES) or is_vendored_path(rel):
            return True
        if any(part.endswith("migrations") for part in posix.parts[:-1]):
            return True
        if rel.startswith("tools/") and posix.name.startswith("check_") and posix.suffix == ".py":
            return True
        return False

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Returns no extra aliases beyond the scanner's base path, name and stem."""
        return ()

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Extracts specific filename templates from docs and non-test Python scripts."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        suffix = posix.suffix.lower()
        base = posix.parent.as_posix()
        base = "" if base == "." else base
        rules: list[GlobRule] = []
        if suffix == ".md":
            for match in K_DOC_TEMPLATE_RE.finditer(text):
                pattern = K_ANGLE_RE.sub("*", match.group(1)).replace("\\", "/").lstrip("./")
                if _is_specific_pattern(pattern):
                    rules.append(GlobRule(base, pattern))
        elif suffix == ".py" and not rel.startswith(("tests/", "tools/")) and "/tests/" not in rel:
            for match in K_FSTRING_RE.finditer(text):
                pattern = K_PLACEHOLDER_RE.sub("*", match.group(1)).replace("\\", "/").lstrip("./")
                if _is_specific_pattern(pattern):
                    rules.append(GlobRule(base, pattern))
        return tuple(rules)

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Returns no opaque directories at the universal layer."""
        return ()

    def extract_python_privates(
        self, entry: FileEntry, text: str,
    ) -> tuple[PythonPrivateDef, ...]:
        """Returns no Python private definitions at the universal layer."""
        return ()
