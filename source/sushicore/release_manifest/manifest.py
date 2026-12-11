# manifest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The release manifest: what a release is and which files it carries."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from .file_digest import FileDigest
from .install_additions import InstallAdditions

#: The file a release carries at its root; the same name as `sushicore.profile.RELEASE_MANIFEST`.
K_FILE_NAME = "sushi-release.json"
#: The version this module writes; the reader says which older versions it takes.
K_FORMAT_VERSION = 1
K_SIGNATURE_KEY = "signature"
K_ADDITIONS_KEY = "install_additions"


@dataclass(frozen=True, slots=True)
class ReleaseManifest:
    """Names one release and every file it holds.

    Attributes:
        product: The module the release is of, such as `sushiengine`.
        version: The release's version, without a leading `v`.
        platform: The platform the release runs on, such as `windows-x64`.
        bundled: The version of each library the release carries inside it, by library name.
        files: Every file of the release but the manifest itself, sorted by path.
        install_additions: The files and folders a placed install gains beyond `files`, such as its
            licence file and `local/`. The signature covers them, so the list that excuses a file
            cannot be edited after sealing. Written only when not empty.
        signature: The publisher's signature of `signed_payload()` in base64; empty when unsigned.
    """

    product: str
    version: str
    platform: str
    bundled: Mapping[str, str] = field(default_factory=dict)
    files: tuple[FileDigest, ...] = ()
    signature: str = ""
    install_additions: InstallAdditions = field(default_factory=InstallAdditions)

    def to_document(self) -> dict:
        """Returns the manifest as the JSON document the current format version writes."""
        document = {
            "format_version": K_FORMAT_VERSION,
            "product": self.product,
            "version": self.version,
            "platform": self.platform,
            "bundled": dict(sorted(self.bundled.items())),
            "files": [{"path": entry.path, "sha256": entry.sha256, "size": entry.size}
                      for entry in self.files],
            K_SIGNATURE_KEY: self.signature,
        }
        if not self.install_additions.is_empty():
            document[K_ADDITIONS_KEY] = {"files": sorted(self.install_additions.files),
                                         "folders": sorted(self.install_additions.folders)}
        return document

    def signed_payload(self) -> bytes:
        """Returns the bytes a signature covers: the document without its signature.

        The keys are sorted and no optional whitespace is written, so two writers produce the
        same bytes for the same manifest.
        """
        document = self.to_document()
        del document[K_SIGNATURE_KEY]
        return json.dumps(document, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True).encode("ascii")

    def with_signature(self, signature: str) -> ReleaseManifest:
        """Returns the manifest carrying *signature* in place of its own."""
        return replace(self, signature=signature)

    def is_signed(self) -> bool:
        """Reports whether the manifest carries a signature."""
        return bool(self.signature)
