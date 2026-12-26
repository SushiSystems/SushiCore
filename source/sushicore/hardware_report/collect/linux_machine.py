# linux_machine.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the machine on Linux, from /proc, /sys and /etc."""

from __future__ import annotations

import platform
from pathlib import Path
from typing import final

from ..record.model import Cache, DisplayAdapter, Machine, Processor

#: The instruction sets worth naming, as the kernel writes them.
K_FEATURES = ("sse4_2", "avx", "avx2", "fma", "f16c", "avx512f", "avx512bw", "avx512_fp16",
              "avx512_bf16", "amx_tile", "asimd", "sve", "sve2")
#: The class of a PCI device that draws: VGA, 3D and other display controllers.
K_DISPLAY_CLASS = "0x03"
K_SIZE_UNITS = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}


@final
class LinuxMachineProbe:
    """Reads the processor, its caches, the memory, the display adapters and the power source."""

    def __init__(self, root: Path = Path("/"), architecture: str | None = None) -> None:
        """Keeps where the file system starts; tests pass a folder of their own."""
        self._root = root
        self._architecture = platform.machine() if architecture is None else architecture

    def read(self) -> Machine:
        """Returns the machine; a value the system does not state is left empty."""
        return Machine(
            system="Linux",
            system_version=" ".join(filter(None, (self._distribution(), self._text(
                "proc/sys/kernel/osrelease")))),
            processor=self._processor(),
            memory_bytes=self._memory_bytes(),
            adapters=self._adapters(),
            on_battery=self._on_battery(),
        )

    def _processor(self) -> Processor:
        """Returns the processor, its cores counted by their package and core numbers."""
        blocks = [_pairs(block) for block in self._text("proc/cpuinfo").split("\n\n") if block]
        first = blocks[0] if blocks else {}
        cores = {(b.get("physical id", "0"), b.get("core id", b.get("processor"))) for b in blocks}
        flags = set((first.get("flags") or first.get("Features") or "").split())
        frequency = self._text("sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq")
        return Processor(
            name=first.get("model name", ""),
            vendor=first.get("vendor_id", first.get("CPU implementer", "")),
            architecture=self._architecture,
            cores=len(cores),
            threads=len(blocks),
            max_mhz=int(frequency) // 1000 if frequency.isdigit() else 0,
            caches=self._caches(),
            features=tuple(name for name in K_FEATURES if name in flags),
        )

    def _caches(self) -> tuple[Cache, ...]:
        """Returns the size of each level, a cache that several threads share counted once."""
        seen: set[tuple[int, str, str]] = set()
        sizes: dict[int, int] = {}
        for index in self._root.glob("sys/devices/system/cpu/cpu[0-9]*/cache/index[0-9]*"):
            level, size, kind, shared = (
                _read(index / name) for name in ("level", "size", "type", "shared_cpu_list"))
            if not level.isdigit() or size[-1:] not in K_SIZE_UNITS:
                continue
            key = (int(level), kind, shared)
            if key not in seen:
                seen.add(key)
                sizes[key[0]] = sizes.get(key[0], 0) + int(size[:-1]) * K_SIZE_UNITS[size[-1]]
        return tuple(Cache(level, sizes[level]) for level in sorted(sizes))

    def _memory_bytes(self) -> int:
        """Returns the memory the kernel manages."""
        total = _pairs(self._text("proc/meminfo")).get("MemTotal", "").split()
        return int(total[0]) * 1024 if total else 0

    def _adapters(self) -> tuple[DisplayAdapter, ...]:
        """Returns the display controllers on the PCI bus; the kernel states numbers, not names."""
        found = []
        for device in sorted(self._root.glob("sys/bus/pci/devices/*")):
            if not _read(device / "class").startswith(K_DISPLAY_CLASS):
                continue
            vendor, model = (_read(device / name).removeprefix("0x") for name in ("vendor", "device"))
            driver = _pairs(_read(device / "uevent"), "=").get("DRIVER", "")
            version = self._text(f"sys/module/{driver}/version") if driver else ""
            found.append(DisplayAdapter(f"PCI {vendor}:{model}", vendor, model,
                                        " ".join(filter(None, (driver, version)))))
        return tuple(found)

    def _on_battery(self) -> bool | None:
        """Returns whether a battery is being emptied, or None for a machine with none."""
        states = [_read(supply / "status") for supply in self._root.glob("sys/class/power_supply/*")
                  if _read(supply / "type") == "Battery"]
        return "Discharging" in states if states else None

    def _distribution(self) -> str:
        """Returns the name the distribution gives itself."""
        return _pairs(self._text("etc/os-release"), "=").get("PRETTY_NAME", "").strip('"')

    def _text(self, relative: str) -> str:
        """Returns the text of a file below the root, or nothing when it cannot be read."""
        return _read(self._root / relative)


def _read(path: Path) -> str:
    """Returns the text of a file, or nothing when it is absent or closed to this user."""
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _pairs(text: str, separator: str = ":") -> dict[str, str]:
    """Returns the names and values of lines such as `name : value`."""
    pairs = (line.partition(separator) for line in text.splitlines())
    return {name.strip(): value.strip() for name, _, value in pairs}
