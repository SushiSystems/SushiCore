# git_source.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Implements FileSource over a local repository using git ls-files and chunked reads."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import final

from sushicore.tools.checking.ignored_paths import drop_ignored, walk_files

K_SMALL_TEXT_BYTES = 256 * 1024
K_CHUNK_CHARS = 65536
K_OVERLAP_CHARS = 128
K_BINARY_PROBE_BYTES = 4096
K_BINARY_EXTENSIONS = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".tiff", ".tif", ".psd", ".tga",
    ".wav", ".mp3", ".ogg", ".flac", ".aac", ".mp4", ".webm", ".mov", ".avi",
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
    ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar", ".whl", ".jar",
    ".exe", ".dll", ".so", ".dylib", ".lib", ".a", ".obj", ".o", ".pdb", ".pyc", ".pyo",
    ".pdf", ".fbx", ".blend", ".glb", ".gltf", ".unitypackage", ".cubemap", ".exr", ".hdr",
    ".sqlite", ".db", ".bin", ".dat",
})


@final
class GitFileSource:
    """Reads repository-owned files via git ls-files with binary skip and chunked streaming."""

    def __init__(self, root: Path) -> None:
        """Initializes the file source rooted at a repository directory."""
        self._root = root.resolve()
        self._cached_path: str = ""
        self._cached_binary: bool = False
        self._cached_small: str | None = None

    def _probe(self, rel_path: str) -> tuple[bool, str | None]:
        """Reads a file once to determine binary status and small-text contents."""
        if rel_path == self._cached_path:
            return self._cached_binary, self._cached_small
        path = self.abs_path(rel_path)
        if path.suffix.lower() in K_BINARY_EXTENSIONS:
            self._cached_path, self._cached_binary, self._cached_small = rel_path, True, None
            return True, None
        try:
            with path.open("rb") as handle:
                raw = handle.read(K_SMALL_TEXT_BYTES + 1)
        except OSError:
            self._cached_path, self._cached_binary, self._cached_small = rel_path, True, None
            return True, None
        if b"\x00" in raw[:K_BINARY_PROBE_BYTES]:
            self._cached_path, self._cached_binary, self._cached_small = rel_path, True, None
            return True, None
        small = raw.decode("utf-8", errors="replace") if len(raw) <= K_SMALL_TEXT_BYTES else None
        self._cached_path, self._cached_binary, self._cached_small = rel_path, False, small
        return False, small

    def list_paths(self) -> tuple[str, ...]:
        """Returns sorted POSIX-relative paths of all tracked and non-ignored files."""
        listed = self._git_ls_files()
        if listed is not None:
            return listed
        files = drop_ignored(self._root, walk_files(self._root))
        result: list[str] = []
        for path in files:
            if ".git" in path.relative_to(self._root).parts:
                continue
            if path.is_file():
                result.append(path.relative_to(self._root).as_posix())
        return tuple(sorted(result))

    def abs_path(self, rel_path: str) -> Path:
        """Returns the absolute path for a POSIX-relative repository path."""
        return self._root / Path(rel_path)

    def is_binary(self, rel_path: str) -> bool:
        """Reports whether the file has a binary extension or contains a NUL byte."""
        return self._probe(rel_path)[0]

    def iter_chunks(self, rel_path: str) -> Iterator[str]:
        """Yields overlapping UTF-8 text chunks for a repository file."""
        path = self.abs_path(rel_path)
        try:
            with path.open("r", encoding="utf-8", errors="replace") as handle:
                tail = ""
                while True:
                    piece = handle.read(K_CHUNK_CHARS)
                    if not piece:
                        break
                    chunk = tail + piece
                    yield chunk
                    tail = piece[-K_OVERLAP_CHARS:] if len(piece) >= K_OVERLAP_CHARS else piece
        except OSError:
            return

    def read_small_text(self, rel_path: str) -> str | None:
        """Returns full text when the file size is within K_SMALL_TEXT_BYTES, else None."""
        return self._probe(rel_path)[1]

    def _git_ls_files(self) -> tuple[str, ...] | None:
        """Returns sorted relative paths from git ls-files, or None outside git."""
        try:
            completed = subprocess.run(
                ["git", "-C", str(self._root), "ls-files", "-z",
                 "--cached", "--others", "--exclude-standard"],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
        except OSError:
            return None
        if completed.returncode != 0:
            return None
        paths = [
            entry for entry in completed.stdout.split("\0")
            if entry and (self._root / entry).is_file()
        ]
        return tuple(sorted(set(paths)))
