# rocm_device_library_index.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the ROCm device libraries a compiler can read in AMD's package repository.

An LLVM reads the bitcode of its own release and older ones, and AMD's newest releases are ahead of
the SYCL compiler. Nothing here names a ROCm version; the repository's listing gives them.
"""

from __future__ import annotations

import dataclasses
import gzip
import re
import typing
import urllib.request

from ..system import USER_AGENT
from .toolkit_vendor import ToolkitSourceError

#: The page AMD serves its Debian repositories from, one folder per ROCm release.
K_REPOSITORY_ROOT = "https://repo.radeon.com/rocm/apt/"

#: A release folder in the listing, such as ``7.2.4/``; a preview such as ``7.0_rc1/`` is none.
K_RELEASE = re.compile(r'href="(\d+(?:\.\d+)+)/"')

#: A distribution folder in the listing of a release, such as ``noble/``.
K_DISTRIBUTION = re.compile(r'href="([a-z]+)/"')

#: The package that holds AMD's compiler; its version starts with the LLVM release.
K_COMPILER_PACKAGE = "rocm-llvm"

K_LIBRARY_PACKAGE = "rocm-device-libs"


class DeviceLibraryIndexError(ToolkitSourceError):
    """AMD's package repository could not be read."""


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class DeviceLibraryPackage:
    """A package of device libraries.

    Args:
        release: The ROCm release it belongs to, such as ``7.1``.
        url: Where it is served.
        sha256: The digest the repository states for it, in hex.
    """

    release: str
    url: str
    sha256: str


def fetch_bytes(url: str) -> bytes:
    """Return the body served at *url*; raises ``OSError`` when it cannot be had."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


@typing.final
class RocmDeviceLibraryIndex:
    """AMD's package repository, read through an injected fetcher.

    Args:
        fetch: Returns the body at a URL; raises ``OSError`` when it cannot.
        root: The repository's URL, ending in ``/``.
    """

    def __init__(self, fetch: typing.Callable[[str], bytes] = fetch_bytes,
                 root: str = K_REPOSITORY_ROOT) -> None:
        """Store the fetcher and the repository's URL."""
        self._fetch = fetch
        self._root = root

    def newest_readable_by(self, llvm_major: int) -> DeviceLibraryPackage | None:
        """Return the package of the newest release whose LLVM is *llvm_major* or older, or None.

        Raises:
            DeviceLibraryIndexError: The repository could not be read.
        """
        try:
            for release in self._releases():
                packages = self._packages(release)
                compiler, libraries = (packages.get(K_COMPILER_PACKAGE),
                                       packages.get(K_LIBRARY_PACKAGE))
                if compiler and libraries and _major(compiler["Version"]) <= llvm_major:
                    return DeviceLibraryPackage(
                        release, f"{self._root}{release}/{libraries['Filename']}",
                        libraries["SHA256"].lower())
        except (OSError, EOFError, KeyError, ValueError) as error:
            raise DeviceLibraryIndexError(
                f"{self._root} could not be read: {type(error).__name__}: {error}") from error
        return None

    def _releases(self) -> list[str]:
        """Return the releases the repository lists, newest first."""
        return sorted(set(K_RELEASE.findall(self._text(self._root))),
                      key=lambda release: [int(part) for part in release.split(".")], reverse=True)

    def _packages(self, release: str) -> dict[str, dict[str, str]]:
        """Return the fields of each package of *release*, by package name.

        Bitcode is the same for every distribution, so the last one listed answers for all.
        """
        folder = f"{self._root}{release}/dists/"
        distributions = sorted(K_DISTRIBUTION.findall(self._text(folder)))
        if not distributions:
            return {}
        listing = gzip.decompress(
            self._fetch(f"{folder}{distributions[-1]}/main/binary-amd64/Packages.gz"))
        paragraphs = (_fields(paragraph)
                      for paragraph in listing.decode("utf-8", errors="replace").split("\n\n"))
        return {fields["Package"]: fields for fields in paragraphs if "Package" in fields}

    def _text(self, url: str) -> str:
        """Return the page at *url* as text."""
        return self._fetch(url).decode("utf-8", errors="replace")


def _major(version: str) -> int:
    """Return the first number of a package version such as ``20.0.0.25425.70100-20~24.04``."""
    return int(version.split(".", 1)[0])


def _fields(paragraph: str) -> dict[str, str]:
    """Return the ``Name: value`` lines of a paragraph; continuation lines are left out."""
    pairs = (line.partition(": ") for line in paragraph.splitlines() if not line.startswith(" "))
    return {name: value.strip() for name, separator, value in pairs if separator}
