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

from .errors import ReleaseManifestError, ReleaseRefusal
from .install_additions import InstallAdditions
from .manifest import K_FILE_NAME, ReleaseManifest
from .reader import parse_release_manifest
from .signing import ReleaseSigner, ReleaseVerifier
from .tree_digest import digest_tree, tree_differences
from .writer import write_release_manifest

K_REPORTED_PROBLEMS = 5
K_NO_ADDITIONS = InstallAdditions()


def seal_release(root: Path, product: str, version: str, platform: str,
                 bundled: Mapping[str, str], signer: ReleaseSigner | None,
                 additions: InstallAdditions = K_NO_ADDITIONS) -> ReleaseManifest:
    """Writes the manifest of the release tree at *root*, over every file the tree holds.

    Args:
        signer: Signs the manifest; None writes an unsigned one, which no verifier accepts.
        additions: What a placed install gains beyond the sealed files; the manifest carries it
            under the signature. None by default.

    Returns:
        The manifest written to `<root>/sushi-release.json`.

    Raises:
        ReleaseManifestError: The manifest cannot be written.
    """
    manifest = ReleaseManifest(product, version, platform, dict(bundled),
                               digest_tree(root, skipped=(K_FILE_NAME,)),
                               install_additions=additions)
    if signer is not None:
        signature = signer.sign(manifest.signed_payload())
        manifest = manifest.with_signature(base64.b64encode(signature).decode("ascii"))
    write_release_manifest(root / K_FILE_NAME, manifest)
    return manifest


def _read_manifest(root: Path) -> ReleaseManifest:
    """Returns the manifest at the top of *root*, refusing it without naming *root*."""
    try:
        text = (root / K_FILE_NAME).read_text(encoding="utf-8")
    except OSError as error:
        raise ReleaseManifestError(
            f"its {K_FILE_NAME} cannot be read: {error.strerror or type(error).__name__}",
            reason=ReleaseRefusal.MANIFEST_UNREADABLE) from error
    try:
        return parse_release_manifest(text)
    except ReleaseManifestError as error:
        raise ReleaseManifestError(str(error), reason=ReleaseRefusal.MANIFEST_MALFORMED) \
            from error


def verify_release(root: Path, verifier: ReleaseVerifier, *,
                   additions: InstallAdditions = K_NO_ADDITIONS) -> ReleaseManifest:
    """Reads the manifest of the release at *root* and proves the tree is the one it signs.

    The error's text names neither *root* nor any absolute path; the caller names the release.

    Args:
        additions: Files and folders the tree may hold beyond the manifest and beyond the
            additions the manifest itself carries (`install_additions`, read only after its
            signature holds); none by default. A file the manifest names is compared with its
            digest whatever any addition says of it.

    Returns:
        The manifest, once its signature and every file digest hold.

    Raises:
        ReleaseManifestError: The manifest is unreadable or unsigned, its signature is not the
            publisher's, or a file of the tree differs from it; `reason` says which, and
            `problems` names the files that differ.
    """
    manifest = _read_manifest(root)
    if not manifest.is_signed():
        raise ReleaseManifestError("the release is not signed", reason=ReleaseRefusal.UNSIGNED)
    try:
        signature = base64.b64decode(manifest.signature, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ReleaseManifestError("the signature of the release is not base64",
                                   reason=ReleaseRefusal.SIGNATURE_NOT_BASE64) from error
    if not verifier.is_signed_by_publisher(manifest.signed_payload(), signature):
        raise ReleaseManifestError("the release is not signed by its publisher",
                                   reason=ReleaseRefusal.NOT_SIGNED_BY_PUBLISHER)
    sealed = manifest.install_additions

    def excused(path: str) -> bool:
        """Reports whether *path* is an addition the manifest or the caller names."""
        return sealed.covers(path) or additions.covers(path)

    problems = tree_differences(root, manifest.files, skipped=(K_FILE_NAME,), excused=excused)
    if problems:
        shown = "; ".join(problem.describe() for problem in problems[:K_REPORTED_PROBLEMS])
        raise ReleaseManifestError(
            f"the release differs from its manifest in {len(problems)} file(s): {shown}",
            reason=ReleaseRefusal.FILES_DIFFER, problems=problems)
    return manifest
