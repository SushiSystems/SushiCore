# writer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Writes a release manifest in the current format version."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .errors import ReleaseManifestError
from .manifest import ReleaseManifest

K_PARTIAL_SUFFIX = ".partial"


def render_release_manifest(manifest: ReleaseManifest) -> str:
    """Returns the text of *manifest* as the file holds it."""
    return json.dumps(manifest.to_document(), indent=2) + "\n"


def write_release_manifest(path: Path, manifest: ReleaseManifest) -> None:
    """Writes *manifest* to *path* through a partial file, so a reader never sees half of it.

    Raises:
        ReleaseManifestError: The file cannot be written.
    """
    partial = path.with_name(path.name + K_PARTIAL_SUFFIX)
    try:
        partial.write_text(render_release_manifest(manifest), encoding="utf-8", newline="\n")
        os.replace(partial, path)
    except OSError as error:
        raise ReleaseManifestError(f"{path} cannot be written: {error}") from error
