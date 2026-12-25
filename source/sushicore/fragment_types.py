# fragment_types.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Holds the types a dependency fragment is read into: its entries, pins and downloads."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import final

#: The platform string that selects the vcpkg column; anything else selects apt.
WINDOWS = "windows"


class Status(str, Enum):
    """What is known about one dependency on this machine."""

    #: Its ``check_cmd`` ran and exited 0.
    SATISFIED = "satisfied"
    #: It names no package for this platform, so there is nothing to install.
    NOT_APPLICABLE = "not applicable"
    #: It names a package and nothing here can say whether it is installed.
    UNKNOWN = "unknown"


@final
@dataclass(frozen=True)
class Download:
    """One file an installer downloads for an entry on one platform, fully pinned."""

    #: The entry that declares it.
    name: str
    #: The release the file belongs to, as the vendor names it.
    version: str
    #: The exact address of the file.
    url: str
    #: The lower-case hex SHA-256 the vendor published for the file.
    sha256: str


@final
@dataclass(frozen=True)
class GitPin:
    """One git checkout an installer makes for an entry, pinned to a full commit."""

    #: The entry that declares it.
    name: str
    #: The tag or branch the commit was resolved from, as a record; it is never fetched.
    ref: str
    #: The full lower-case 40-hex hash the checkout must end at.
    commit: str


@final
@dataclass(frozen=True)
class KeyPin:
    """One signing key an installer trusts for an entry, pinned to its full fingerprint."""

    #: The entry that declares it.
    name: str
    #: The full lower-case 40-hex fingerprint of the primary key.
    fingerprint: str


@final
@dataclass(frozen=True)
class Dependency:
    """One entry of a fragment, as the file declares it."""

    name: str
    description: str = ""
    required: bool = True
    gpu_only: bool = False
    linux_apt: list[str] = field(default_factory=list)
    windows_vcpkg: list[str] = field(default_factory=list)
    check_cmd: list[str] = field(default_factory=list)
    provides: str = ""
    #: Platform to the lower-case hex SHA-256 of the file downloaded for it there.
    sha256: dict[str, str] = field(default_factory=dict)
    #: The release every download of the entry belongs to; empty when it declares none.
    version: str = ""
    #: Platform to the exact address of the file downloaded for it there.
    url: dict[str, str] = field(default_factory=dict)
    #: The tag or branch the ``commit`` was resolved from; empty when the entry pins no commit.
    ref: str = ""
    #: The full 40-hex commit a clone of the entry ends at; empty when it pins none.
    commit: str = ""
    #: The full 40-hex fingerprint of the signing key the entry trusts; empty when it pins none.
    fingerprint: str = ""

    def git_pin(self) -> GitPin | None:
        """Return the pinned commit of the entry, or None when it pins none."""
        return GitPin(self.name, self.ref, self.commit) if self.commit else None

    def key_pin(self) -> KeyPin | None:
        """Return the pinned key fingerprint of the entry, or None when it pins none."""
        return KeyPin(self.name, self.fingerprint) if self.fingerprint else None

    def download_for(self, platform: str) -> Download | None:
        """Return the pinned download for *platform*, or None when the entry has none there."""
        if platform not in self.url or platform not in self.sha256:
            return None
        return Download(self.name, self.version, self.url[platform], self.sha256[platform])

    def packages_for(self, platform: str) -> list[str]:
        """Package names for *platform*: the vcpkg ports on Windows, apt elsewhere."""
        return self.windows_vcpkg if platform == WINDOWS else self.linux_apt

    def digest_for(self, platform: str) -> str:
        """Return the SHA-256 pinned for the *platform* download, or '' when none is."""
        return self.sha256.get(platform, "")


@final
@dataclass(frozen=True)
class SushiPin:
    """One Sushi library a module links, pinned to a release tag and its commit."""

    name: str
    #: The release tag, such as ``v0.3.0``.
    version: str
    #: The full 40-hex hash the tag points at.
    commit: str


@final
@dataclass(frozen=True)
class Fragment:
    """What one fragment file declares."""

    dependencies: list[Dependency]
    depends_on: list[str]
    pins: list[SushiPin] = field(default_factory=list)
    #: The command of the module's own CLI, such as ``sr``; empty when the module names none.
    cli: str = ""
    #: Git pathspecs the source hash of a package build leaves out, besides the built-in ones.
    package_exclude: list[str] = field(default_factory=list)
    #: Consumer boundary ABI: ``"cpp"`` (compiler-matched) or ``"c"`` (platform C ABI).
    abi: str = "cpp"
    #: Whether the library builds with its own CLI toolchain instead of the consumer's compiler.
    own_toolchain: bool = False
    #: The environment variables whose value changes what the module's build makes.
    build_environment: list[str] = field(default_factory=list)
