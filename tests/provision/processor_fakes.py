# processor_fakes.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The wheels, the pins and the unpacked trees the tests of the processor's driver share."""

from __future__ import annotations

import hashlib
import io
import zipfile
from pathlib import Path

from sushicore.deps_fragment import Download
from sushicore.provision.fragments import Dependency
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.opencl_processors import OpenClProcessor
from sushicore.provision.processor_driver import K_PROCESSOR_DRIVER
from sushicore.provision.toolchains.stamp import write_toolchain_stamp

K_RYZEN = OpenClProcessor("AMD Ryzen 5 7600X", "Intel(R) OpenCL", "2026.21")

#: The files each package puts on Windows, by their names in its wheel.
K_WINDOWS_WHEELS = {
    "intel-opencl-rt": {"intel_opencl_rt-9.data/data/Library/bin/intelocl64.dll": b"driver",
                        "intel_opencl_rt-9.data/data/Library/bin/cl.cfg":
                            b"CL_CONFIG_USE_VTUNE = False\r\nCL_CONFIG_TBB_DLL_PATH =\r\n",
                        "intel_opencl_rt-9.dist-info/LICENSE.txt": b"terms"},
    "tbb": {"tbb-9.data/data/Library/bin/tbb12.dll": b"threads"},
    "tcmlib": {"tcmlib-9.data/data/Library/bin/tcm.dll": b"composer"},
    "intel-cmplr-lic-rt": {"intel_cmplr_lic_rt-9.dist-info/LICENSE.txt": b"terms"},
}


def wheel(files: dict[str, bytes]) -> bytes:
    """Return a wheel that holds *files*."""
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return body.getvalue()


class WheelIndex:
    """Serves wheels in place of PyPI and counts what was fetched."""

    def __init__(self, wheels: dict[str, dict[str, bytes]] | None = None) -> None:
        """Pack *wheels*, the four of Windows when omitted."""
        self._bodies = {name: wheel(files) for name, files in (wheels or K_WINDOWS_WHEELS).items()}
        self.fetched: list[str] = []

    def fetch(self, url: str, target: Path) -> None:
        """Write the wheel at *url* to *target*."""
        name = url.rpartition("/")[2]
        self.fetched.append(name)
        target.write_bytes(self._bodies[name])

    def downloads(self) -> dict[str, Download]:
        """Return the pin of each wheel."""
        return {name: Download(name, "2026.3.0", f"https://example.invalid/{name}",
                               hashlib.sha256(body).hexdigest())
                for name, body in self._bodies.items()}

    def source(self) -> InMemoryDependencySource:
        """Return the fragments of a module that pins the wheels on Windows."""
        return InMemoryDependencySource([
            Dependency(name=name, required=False, version=pin.version, url={"windows": pin.url},
                       sha256={"windows": pin.sha256}, owner="sushiruntime")
            for name, pin in self.downloads().items()])


def unpacked(home: Path, *files: str) -> Path:
    """Write *files* as a driver ``setup`` finished below the dependency root *home*."""
    root = home / "toolchains" / K_PROCESSOR_DRIVER
    root.mkdir(parents=True, exist_ok=True)
    for name in files:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(b"library")
    write_toolchain_stamp(root, "PyPI", "2026.3.0")
    return root
