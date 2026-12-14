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
K_ROUTING_CONFIG_PREFIXES = ("astro.config.", "next.config.")


@final
class JsTsAdapter:
    """Identifies Next.js/Astro/Vite roots, declaration files, barrel indexes and public URL aliases."""

    def __init__(self) -> None:
        """Initializes the per-repository cache of package and routing-config folders."""
        self._cached_for: frozenset[str] | None = None
        self._package_dirs: frozenset[tuple[str, ...]] = frozenset()
        self._config_dirs: frozenset[tuple[str, ...]] = frozenset()

    def _load_folders(self, all_paths: frozenset[str]) -> None:
        """Collects the folders holding a package.json or an astro/next config, once per path set."""
        if self._cached_for is all_paths:
            return
        packages: set[tuple[str, ...]] = set()
        configs: set[tuple[str, ...]] = set()
        for path in all_paths:
            posix = PurePosixPath(path)
            if posix.name == "package.json":
                packages.add(posix.parent.parts)
            elif posix.name.startswith(K_ROUTING_CONFIG_PREFIXES):
                configs.add(posix.parent.parts)
        self._cached_for = all_paths
        self._package_dirs = frozenset(packages)
        self._config_dirs = frozenset(configs)

    def _is_routed_page(self, parts: tuple[str, ...], all_paths: frozenset[str]) -> bool:
        """Reports whether a pages/ folder in parts lies in a package with an astro or next config."""
        self._load_folders(all_paths)
        for index, part in enumerate(parts):
            if part != "pages":
                continue
            for depth in range(index, -1, -1):
                folder = parts[:depth]
                if folder in self._config_dirs:
                    return True
                if folder in self._package_dirs:
                    break
        return False

    def _is_static_folder_file(self, parts: tuple[str, ...], all_paths: frozenset[str]) -> bool:
        """Reports whether a public/ folder in parts sits beside a package.json or a routing config."""
        self._load_folders(all_paths)
        for index, part in enumerate(parts):
            if part == "public" and (
                parts[:index] in self._package_dirs or parts[:index] in self._config_dirs
            ):
                return True
        return False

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
        directory_parts = posix.parent.parts
        if self._is_routed_page(directory_parts, all_paths):
            return True
        if self._is_static_folder_file(directory_parts, all_paths):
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
