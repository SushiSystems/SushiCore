# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The release manifest a binary install carries: its format, its digests and its signature."""

from __future__ import annotations

from .ed25519 import Ed25519Signer, Ed25519Verifier, generate_key_pair
from .errors import FileDifference, FileProblem, ReleaseManifestError, ReleaseRefusal
from .file_digest import FileDigest
from .install_additions import InstallAdditions
from .manifest import K_FILE_NAME, K_FORMAT_VERSION, ReleaseManifest
from .reader import parse_release_manifest, read_release_manifest
from .signing import ReleaseSigner, ReleaseVerifier
from .tree_digest import digest_tree, tree_differences, tree_problems
from .verification import seal_release, verify_release
from .writer import render_release_manifest, write_release_manifest

__all__ = [
    "Ed25519Signer",
    "Ed25519Verifier",
    "FileDifference",
    "FileDigest",
    "FileProblem",
    "InstallAdditions",
    "K_FILE_NAME",
    "K_FORMAT_VERSION",
    "ReleaseManifest",
    "ReleaseManifestError",
    "ReleaseRefusal",
    "ReleaseSigner",
    "ReleaseVerifier",
    "digest_tree",
    "generate_key_pair",
    "parse_release_manifest",
    "read_release_manifest",
    "render_release_manifest",
    "seal_release",
    "tree_differences",
    "tree_problems",
    "verify_release",
    "write_release_manifest",
]
