# js_ts.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Supplies JavaScript and TypeScript framework roots and barrel/public aliases."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import final

from sushicore.tools.unlinked.model import FileEntry, GlobRule, PythonPrivateDef

K_JS_EXTS = frozenset({".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"})
K_NEXT_ROUTE_STEMS = frozenset({
    "page", "layout", "loading", "error", "global-error", "not-found", "template",
    "default", "route", "opengraph-image", "twitter-image", "icon", "apple-icon",
    "robots", "sitemap", "manifest", "middleware", "instrumentation",
})
K_PUBLIC_ROOT_NAMES = frozenset({"favicon.ico", "robots.txt", "sitemap.xml", "manifest.json", "site.webmanifest"})
K_TEST_PREFIXES = ("__tests__/", "e2e/", "cypress/", "playwright/", "tests/")


@final
class JsTsAdapter:
    """Identifies Next.js/Vite roots, declaration files, barrel indexes and public URL aliases."""

    def detect(self, paths: frozenset[str]) -> bool:
        """Reports whether the repository contains package.json or JS/TS files."""
        return any(
            path == "package.json" or PurePosixPath(path).suffix.lower() in K_JS_EXTS
            for path in paths
        )

    def is_root(self, entry: FileEntry, all_paths: frozenset[str]) -> bool:
        """Reports whether a JS/TS file is a framework route, config, declaration or test."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        name = posix.name
        if name.endswith(".d.ts") or ".config." in name or name.startswith("tsconfig"):
            return True
        if name.startswith((".eslintrc", ".prettierrc", "next-env.")):
            return True
        if ".test." in name or ".spec." in name or rel.startswith(K_TEST_PREFIXES) or "/__tests__/" in rel:
            return True
        if rel.startswith(("pages/", "src/pages/")):
            return True
        if (rel.startswith(("app/", "src/app/")) or "/app/" in rel) and posix.stem in K_NEXT_ROUTE_STEMS:
            return True
        if rel.startswith("public/") and name in K_PUBLIC_ROOT_NAMES:
            return True
        return False

    def aliases_of(self, entry: FileEntry, text: str | None) -> tuple[tuple[str, str], ...]:
        """Returns parent-directory aliases for index files and URL aliases for public/ files."""
        rel = entry.rel_path
        posix = PurePosixPath(rel)
        aliases: list[tuple[str, str]] = []
        if posix.suffix.lower() in K_JS_EXTS and posix.stem == "index":
            parent = posix.parent.name
            if parent and parent not in ("src", "app", "pages", "."):
                aliases.append((rel, parent))
        if rel.startswith("public/"):
            url_path = rel[len("public/"):]
            aliases.append((rel, url_path))
        return tuple(aliases)

    def extract_globs(self, entry: FileEntry, text: str) -> tuple[GlobRule, ...]:
        """Returns no extra globs beyond universal glob extraction."""
        return ()

    def opaque_dirs(self, entry: FileEntry, text: str) -> tuple[str, ...]:
        """Returns no opaque directories for JS/TS repositories."""
        return ()

    def extract_python_privates(
        self, entry: FileEntry, text: str,
    ) -> tuple[PythonPrivateDef, ...]:
        """Returns no Python private definitions for JS/TS files."""
        return ()
