# verification.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Signs a release tree and proves an unpacked release is what its publisher signed."""

from __future__ import annotations

import base64
import binascii
from collections.abc import Mapping
from pathlib import Path

from .errors import ReleaseManifestError
from .manifest import K_FILE_NAME, ReleaseManifest
from .reader import read_release_manifest
from .signing import ReleaseSigner, ReleaseVerifier
from .tree_digest import digest_tree, tree_problems
from .writer import write_release_manifest

K_REPORTED_PROBLEMS = 5


def seal_release(root: Path, product: str, version: str, platform: str,
                 bundled: Mapping[str, str], signer: ReleaseSigner | None) -> ReleaseManifest:
    """Writes the manifest of the release tree at *root*, over every file the tree holds.

    Args:
        signer: Signs the manifest; None writes an unsigned one, which no verifier accepts.

    Returns:
        The manifest written to `<root>/sushi-release.json`.

    Raises:
        ReleaseManifestError: The manifest cannot be written.
    """
    manifest = ReleaseManifest(product, version, platform, dict(bundled),
                               digest_tree(root, skipped=(K_FILE_NAME,)))
    if signer is not None:
        signature = signer.sign(manifest.signed_payload())
        manifest = manifest.with_signature(base64.b64encode(signature).decode("ascii"))
    write_release_manifest(root / K_FILE_NAME, manifest)
    return manifest


def verify_release(root: Path, verifier: ReleaseVerifier) -> ReleaseManifest:
    """Reads the manifest of the release at *root* and proves the tree is the one it signs.

    Returns:
        The manifest, once its signature and every file digest hold.

    Raises:
        ReleaseManifestError: The manifest is unreadable or unsigned, its signature is not the
            publisher's, or a file of the tree differs from it.
    """
    manifest = read_release_manifest(root / K_FILE_NAME)
    if not manifest.is_signed():
        raise ReleaseManifestError(f"the release at {root} is not signed")
    try:
        signature = base64.b64decode(manifest.signature, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ReleaseManifestError(f"the signature of the release at {root} is not base64") \
            from error
    if not verifier.is_signed_by_publisher(manifest.signed_payload(), signature):
        raise ReleaseManifestError(f"the release at {root} is not signed by its publisher")
    problems = tree_problems(root, manifest.files, skipped=(K_FILE_NAME,))
    if problems:
        shown = "; ".join(problems[:K_REPORTED_PROBLEMS])
        raise ReleaseManifestError(
            f"the release at {root} differs from its manifest in {len(problems)} file(s): {shown}")
    return manifest
