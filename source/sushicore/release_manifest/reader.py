# reader.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads a release manifest of any version this module has written."""

from __future__ import annotations

import json
from pathlib import Path

from .errors import ReleaseManifestError
from .file_digest import FileDigest
from .install_additions import InstallAdditions
from .manifest import K_ADDITIONS_KEY, K_FORMAT_VERSION, K_SIGNATURE_KEY, ReleaseManifest

K_SHA256_LENGTH = 64


def _text(document: dict, key: str) -> str:
    """Returns the non-empty string *document* holds under *key*."""
    value = document.get(key)
    if not isinstance(value, str) or not value:
        raise ReleaseManifestError(f"the release manifest names no {key}")
    return value


def _file(entry: object) -> FileDigest:
    """Returns the file record of one element of `files`."""
    if not isinstance(entry, dict):
        raise ReleaseManifestError("a file entry of the release manifest is not an object")
    path, digest, size = entry.get("path"), entry.get("sha256"), entry.get("size")
    if not isinstance(path, str) or not path or path.startswith("/") or ".." in path.split("/"):
        raise ReleaseManifestError(f"the release manifest names the file path {path!r}, which "
                                   "is empty or leaves the release root")
    if not isinstance(digest, str) or len(digest) != K_SHA256_LENGTH:
        raise ReleaseManifestError(f"{path}: the release manifest holds no SHA-256 for it")
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        raise ReleaseManifestError(f"{path}: the release manifest holds no size for it")
    return FileDigest(path, digest.lower(), size)


def _additions(document: dict) -> InstallAdditions:
    """Returns the install additions of *document*; none when it has no such key."""
    value = document.get(K_ADDITIONS_KEY, {})
    if not isinstance(value, dict) or set(value) - {"files", "folders"}:
        raise ReleaseManifestError(f"the release manifest's {K_ADDITIONS_KEY} is not an object "
                                   "of `files` and `folders`")
    lists = {key: value.get(key, []) for key in ("files", "folders")}
    for key, paths in lists.items():
        if not isinstance(paths, list) or not all(isinstance(path, str) for path in paths):
            raise ReleaseManifestError(f"the release manifest's {K_ADDITIONS_KEY} {key} are "
                                       "not a list of text")
    return InstallAdditions(files=frozenset(lists["files"]), folders=frozenset(lists["folders"]))


def _read_version_1(document: dict) -> ReleaseManifest:
    """Reads a document of format version 1."""
    bundled = document.get("bundled", {})
    files = document.get("files", [])
    signature = document.get(K_SIGNATURE_KEY, "")
    if not isinstance(bundled, dict) or not all(
            isinstance(name, str) and isinstance(version, str)
            for name, version in bundled.items()):
        raise ReleaseManifestError("the release manifest's bundled versions are not text")
    if not isinstance(files, list):
        raise ReleaseManifestError("the release manifest's files are not a list")
    if not isinstance(signature, str):
        raise ReleaseManifestError("the release manifest's signature is not text")
    return ReleaseManifest(
        product=_text(document, "product"), version=_text(document, "version"),
        platform=_text(document, "platform"), bundled=dict(bundled),
        files=tuple(sorted((_file(entry) for entry in files), key=lambda entry: entry.path)),
        signature=signature, install_additions=_additions(document))


def parse_release_manifest(text: str) -> ReleaseManifest:
    """Reads a release manifest from its *text*.

    Raises:
        ReleaseManifestError: The text is not a JSON object, a field is missing or malformed,
            or the format version is not one this reader takes.
    """
    try:
        document = json.loads(text)
    except ValueError as error:
        raise ReleaseManifestError(f"the release manifest is not JSON: {error}") from error
    if not isinstance(document, dict):
        raise ReleaseManifestError("the release manifest is not a JSON object")
    version = document.get("format_version")
    if version != K_FORMAT_VERSION:
        raise ReleaseManifestError(
            f"the release manifest is format version {version!r}; this reader takes version "
            f"{K_FORMAT_VERSION}")
    return _read_version_1(document)


def read_release_manifest(path: Path) -> ReleaseManifest:
    """Reads the release manifest at *path*.

    Raises:
        ReleaseManifestError: The file cannot be read, or `parse_release_manifest` refuses it.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ReleaseManifestError(f"{path} cannot be read: {error}") from error
    return parse_release_manifest(text)
