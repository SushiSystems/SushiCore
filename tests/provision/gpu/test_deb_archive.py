# test_deb_archive.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests reading the files of a Debian package."""

from __future__ import annotations

import pytest

from sushicore.provision.gpu.deb_archive import DebArchiveError, read_deb_files

from .debian_package import ar_archive, debian_package

pytestmark = pytest.mark.small


def test_the_files_of_a_package_come_by_their_installed_path():
    """Skips the members before the data, one of them of an odd length."""
    package = debian_package({"./opt/rocm/ockl.bc": b"BC", "opt/rocm/LICENSE.TXT": b"text"})

    assert read_deb_files(package) == {"opt/rocm/ockl.bc": b"BC", "opt/rocm/LICENSE.TXT": b"text"}


@pytest.mark.parametrize(("content", "message"), [
    (b"PK\x03\x04", "no Debian package"),
    (ar_archive({"debian-binary": b"2.0\n"}), "holds no data.tar"),
    (ar_archive({"data.tar.gz": b"not a tar"}), "cannot be read"),
    (b"!<arch>\n" + b"x" * 60, "states no size"),
], ids=["another file", "no data", "broken data", "broken header"])
def test_bytes_that_are_no_package_are_refused(content, message):
    """Says what is wrong with them."""
    with pytest.raises(DebArchiveError, match=message):
        read_deb_files(content)
