# windows_machine.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads the machine on Windows, through the management classes PowerShell gives."""

from __future__ import annotations

import ctypes
import json
import logging
import platform
import re
import subprocess
from collections.abc import Callable
from typing import Any, final

from ..record.model import Cache, DisplayAdapter, Machine, Processor

_log = logging.getLogger(__name__)

K_QUERY_SECONDS = 60.0
#: Each management class that is read, with the properties taken from it; none names a serial number.
K_CLASSES = {
    "processor": ("Win32_Processor", "Name,Manufacturer,NumberOfCores,NumberOfLogicalProcessors,"
                                     "MaxClockSpeed"),
    "cache": ("Win32_CacheMemory", "Level,InstalledSize"),
    "memory": ("Win32_PhysicalMemory", "Capacity,ConfiguredClockSpeed"),
    "adapter": ("Win32_VideoController", "Name,DriverVersion,PNPDeviceID"),
    "battery": ("Win32_Battery", "BatteryStatus"),
}
#: The number `IsProcessorFeaturePresent` takes for each instruction set.
K_FEATURES = {"sse4.2": 38, "avx": 39, "avx2": 40, "avx512f": 41}
#: `Win32_CacheMemory` numbers the first level of cache 3.
K_FIRST_CACHE_LEVEL = 3
#: The battery status that says the machine runs on its battery.
K_DISCHARGING = 1
K_ADAPTER_ID = re.compile(r"VEN_([0-9A-F]{4})&DEV_([0-9A-F]{4})", re.IGNORECASE)


@final
class WindowsMachineProbe:
    """Reads the processor, its caches, the memory, the display adapters and the power source."""

    def __init__(self, query: Callable[[str], str] | None = None,
                 has_feature: Callable[[int], bool] | None = None,
                 architecture: str | None = None, version: str | None = None) -> None:
        """Keeps what the probe asks the machine; tests pass their own.

        Args:
            query: Runs one PowerShell script and returns what it printed.
            has_feature: Tells whether the processor has the instruction set of that number.
            architecture: The processor's architecture; this machine's when None.
            version: The version of Windows; this machine's when None.
        """
        self._query = query or _powershell
        self._has_feature = has_feature or _processor_has
        self._architecture = platform.machine() if architecture is None else architecture
        self._version = platform.version() if version is None else version

    def read(self) -> Machine:
        """Returns the machine; a value the system does not state is left empty."""
        found = self._classes()
        processors = found["processor"]
        first = processors[0] if processors else {}
        memory = found["memory"]
        speeds = [_whole(module, "ConfiguredClockSpeed") for module in memory]
        batteries = found["battery"]
        return Machine(
            system="Windows",
            system_version=self._version,
            processor=Processor(
                name=_text(first, "Name"),
                vendor=_text(first, "Manufacturer"),
                architecture=self._architecture,
                cores=sum(_whole(processor, "NumberOfCores") for processor in processors),
                threads=sum(_whole(p, "NumberOfLogicalProcessors") for p in processors),
                max_mhz=_whole(first, "MaxClockSpeed"),
                caches=_caches(found["cache"]),
                features=tuple(name for name, number in K_FEATURES.items()
                               if self._has_feature(number)),
            ),
            memory_bytes=sum(_whole(module, "Capacity") for module in memory),
            memory_mhz=min(speeds, default=0),
            memory_modules=len(memory),
            adapters=tuple(_adapter(adapter) for adapter in found["adapter"]),
            on_battery=(any(_whole(b, "BatteryStatus") == K_DISCHARGING for b in batteries)
                        if batteries else None),
        )

    def _classes(self) -> dict[str, list[dict[str, Any]]]:
        """Returns the instances of every class of K_CLASSES, none of them when the query failed."""
        parts = ";".join(
            f"'{key}'=@(Get-CimInstance {name} -ErrorAction SilentlyContinue | "
            f"Select-Object {properties})" for key, (name, properties) in K_CLASSES.items())
        script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                  f"@{{{parts}}} | ConvertTo-Json -Depth 3 -Compress")
        try:
            found = json.loads(self._query(script))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            _log.warning("the machine could not be read through PowerShell: %s", error)
            found = {}
        return {key: [item for item in found.get(key) or [] if isinstance(item, dict)]
                for key in K_CLASSES}


def _caches(rows: list[dict[str, Any]]) -> tuple[Cache, ...]:
    """Returns the size of each level, the parts of one level added up."""
    sizes: dict[int, int] = {}
    for row in rows:
        level = _whole(row, "Level") - K_FIRST_CACHE_LEVEL + 1
        if level > 0:
            sizes[level] = sizes.get(level, 0) + _whole(row, "InstalledSize") * 1024
    return tuple(Cache(level, sizes[level]) for level in sorted(sizes))


def _adapter(row: dict[str, Any]) -> DisplayAdapter:
    """Returns a display adapter; of its hardware path only the maker and the model are kept."""
    ids = K_ADAPTER_ID.search(_text(row, "PNPDeviceID"))
    vendor, device = (part.lower() for part in ids.groups()) if ids else ("", "")
    return DisplayAdapter(_text(row, "Name"), vendor, device, _text(row, "DriverVersion"))


def _text(row: dict[str, Any], key: str) -> str:
    """Returns a property as text without the spaces a maker pads it with."""
    return str(row.get(key) or "").strip()


def _whole(row: dict[str, Any], key: str) -> int:
    """Returns a property as a whole number, 0 when the system leaves it empty."""
    return int(row.get(key) or 0)


def _powershell(script: str) -> str:
    """Runs *script* in Windows PowerShell and returns what it printed."""
    done = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, check=True, timeout=K_QUERY_SECONDS, stdin=subprocess.DEVNULL)
    return done.stdout.decode("utf-8", errors="replace")


def _processor_has(number: int) -> bool:
    """Returns whether Windows says the processor has the instruction set *number*."""
    return bool(ctypes.WinDLL("kernel32").IsProcessorFeaturePresent(number))
