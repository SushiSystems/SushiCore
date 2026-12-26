# test_library_finder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests which libraries are packed with a program."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.hardware_report.errors import KitError
from sushicore.hardware_report.kit.library_finder import LinuxLibraryFinder, WindowsLibraryFinder

from .windows_image import image_importing

pytestmark = pytest.mark.medium


@pytest.fixture
def machine(tmp_path) -> Path:
    """Writes a program, the libraries beside it and on PATH, and a system folder."""
    files = {
        "bin/bench.exe": ["core.dll", "KERNEL32.dll", "VCRUNTIME140.dll", "api-ms-win-crt-heap.dll"],
        "bin/core.dll": ["sycl8.dll"],
        "toolchain/sycl8.dll": ["core.dll"],
        "system/KERNEL32.dll": [],
        "system/VCRUNTIME140.dll": [],
    }
    for name, libraries in files.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(image_importing(libraries))
    return tmp_path


def _found(machine: Path, path: str) -> list[str]:
    """Returns the names of the libraries found with *path* as the search path."""
    finder = WindowsLibraryFinder(machine / "system")
    return [found.name.lower() for found in finder.find([machine / "bin/bench.exe"], {"Path": path})]


def test_the_libraries_of_libraries_are_found(machine):
    """Follows a circle once, packs the compiler's runtime and leaves the system's libraries."""
    if not (machine / "SYSTEM").exists():
        pytest.skip("the file system tells upper case from lower case, as Windows does not")
    assert _found(machine, str(machine / "toolchain")) == ["core.dll", "sycl8.dll", "vcruntime140.dll"]


def test_a_library_that_is_nowhere_is_named(machine):
    """Raises with the library and who needs it."""
    with pytest.raises(KitError, match="core.dll needs sycl8.dll"):
        _found(machine, "")


def test_linux_leaves_the_c_library_to_the_machine():
    """Packs what the loader found apart from the libraries a machine's drivers share."""
    text = ("\tlinux-vdso.so.1 (0x00007ffc)\n"
            "\tlibsycl.so.8 => /opt/lib/libsycl.so.8 (0x00007f01)\n"
            "\tlibc.so.6 => /lib/libc.so.6 (0x00007f02)\n"
            "\tlibstdc++.so.6 => /lib/libstdc++.so.6 (0x00007f04)\n"
            "\t/lib64/ld-linux-x86-64.so.2 (0x00007f03)\n")
    found = LinuxLibraryFinder(lambda program, environment: text).find([Path("bench")], {})
    assert found == [Path("/opt/lib/libsycl.so.8")]


@pytest.mark.parametrize("place", ["/lib/libcuda.so.1 (0x00007f01)", "not found"])
def test_linux_leaves_the_graphics_driver_to_the_machine(place):
    """A packed driver would not match the kernel module of another machine, or be there at all."""
    finder = LinuxLibraryFinder(lambda program, environment: f"\tlibcuda.so.1 => {place}\n")
    assert finder.find([Path("libur_adapter_cuda.so.0")], {}) == []


def test_linux_names_a_library_the_loader_misses():
    """Raises with the name `ldd` prints."""
    finder = LinuxLibraryFinder(lambda program, environment: "\tlibsycl.so.8 => not found\n")
    with pytest.raises(KitError, match="bench needs libsycl.so.8"):
        finder.find([Path("bench")], {})
