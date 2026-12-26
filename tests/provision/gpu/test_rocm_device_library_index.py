# test_rocm_device_library_index.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests finding the device libraries a compiler reads."""

from __future__ import annotations

import gzip

import pytest

from sushicore.provision.gpu.rocm_device_library_index import (
    DeviceLibraryIndexError, DeviceLibraryPackage, RocmDeviceLibraryIndex)

pytestmark = pytest.mark.small

K_ROOT = "https://example.invalid/apt/"


def _packages(llvm: str, sha256: str) -> bytes:
    """Returns a package listing with AMD's compiler of *llvm* and its device libraries."""
    return gzip.compress(
        f"Package: rocm-llvm\nVersion: {llvm}.0.0.1-1~24.04\nDescription: compiler\n more: text\n\n"
        f"Package: rocm-device-libs\nVersion: 1.0.0\nFilename: pool/libs_{llvm}.deb\n"
        f"SHA256: {sha256}\n".encode())


def _index(**overrides: bytes | None) -> RocmDeviceLibraryIndex:
    """Returns the index of a repository with 7.1.1 of LLVM 20 and 7.10 of LLVM 22."""
    pages = {
        "": b'<a href="7.1.1/">7.1.1/</a><a href="7.10/">7.10/</a><a href="7.11_rc1/">rc</a>'
            b'<a href="latest/">latest</a>',
        "7.10/dists/": b'<a href="../">up</a><a href="noble/">noble/</a>',
        "7.10/dists/noble/main/binary-amd64/Packages.gz": _packages("22", "AA"),
        "7.1.1/dists/": b'<a href="jammy/">jammy/</a><a href="noble/">noble/</a>',
        "7.1.1/dists/noble/main/binary-amd64/Packages.gz": _packages("20", "BB"),
    } | overrides

    def fetch(url: str) -> bytes:
        page = pages.get(url.removeprefix(K_ROOT))
        if page is None:
            raise OSError(f"404 {url}")
        return page

    return RocmDeviceLibraryIndex(fetch, K_ROOT)


@pytest.mark.parametrize(("llvm", "package"), [
    (22, DeviceLibraryPackage("7.10", K_ROOT + "7.10/pool/libs_22.deb", "aa")),
    (21, DeviceLibraryPackage("7.1.1", K_ROOT + "7.1.1/pool/libs_20.deb", "bb")),
    (19, None),
])
def test_the_newest_release_the_compiler_reads_is_found(llvm, package):
    """Counts 7.10 as newer than 7.1.1, and a release candidate as none."""
    assert _index().newest_readable_by(llvm) == package


@pytest.mark.parametrize("pages", [
    {"": None}, {"7.10/dists/noble/main/binary-amd64/Packages.gz": b"not gzip"},
], ids=["no listing", "broken packages"])
def test_a_repository_that_cannot_be_read_is_an_error(pages):
    """Names the repository in place of answering that nothing fits."""
    with pytest.raises(DeviceLibraryIndexError, match=K_ROOT):
        _index(**pages).newest_readable_by(22)
