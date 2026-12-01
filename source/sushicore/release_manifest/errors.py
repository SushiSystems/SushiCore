# errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The failures a release manifest reports as one line, and the data a refusal carries."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from typing import final

from ..errors import SushiCoreError


class ReleaseRefusal(str, Enum):
    """Names why `verify_release` refused a release tree."""

    #: The manifest file cannot be read.
    MANIFEST_UNREADABLE = "manifest_unreadable"
    #: The reader refused the manifest's text.
    MANIFEST_MALFORMED = "manifest_malformed"
    #: The manifest carries no signature.
    UNSIGNED = "unsigned"
    #: The signature is not base64.
    SIGNATURE_NOT_BASE64 = "signature_not_base64"
    #: The verifier refused the signature.
    NOT_SIGNED_BY_PUBLISHER = "not_signed_by_publisher"
    #: A file of the tree differs from the manifest.
    FILES_DIFFER = "files_differ"


class FileDifference(str, Enum):
    """Names how one file of a tree differs from the digests a manifest records."""

    #: The manifest names the file and the tree lacks it.
    MISSING = "missing"
    #: The tree holds the file and the manifest does not name it.
    UNNAMED = "not named by the manifest"
    #: The file's size or digest is not the recorded one.
    CHANGED = "changed"


@final
@dataclass(frozen=True, slots=True)
class FileProblem:
    """Names one file of a tree that differs from its manifest, and how.

    Attributes:
        path: The file's path under the release root, with `/` separators.
        difference: How the file differs.
    """

    path: str
    difference: FileDifference

    def describe(self) -> str:
        """Returns the problem as one line, `<path>: <difference>`."""
        return f"{self.path}: {self.difference.value}"


class ReleaseManifestError(SushiCoreError):
    """Reports a release manifest that cannot be read, written or trusted.

    Attributes:
        reason: Why `verify_release` refused the tree; None for every other failure.
        problems: The files that differ when *reason* is `FILES_DIFFER`; empty otherwise.
    """

    def __init__(self, message: str = "", *, reason: ReleaseRefusal | None = None,
                 problems: Iterable[FileProblem] = ()) -> None:
        """Takes the one-line message and, for a refusal, its reason and the files it names."""
        super().__init__(message)
        self.reason = reason
        self.problems = tuple(problems)
