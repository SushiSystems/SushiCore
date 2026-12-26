# test_linux_machine.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests what is read from the files of a Linux machine."""

from __future__ import annotations

from pathlib import Path

import pytest

from sushicore.hardware_report.collect.linux_machine import LinuxMachineProbe
from sushicore.hardware_report.record.model import Cache, DisplayAdapter

pytestmark = pytest.mark.medium

K_THREAD = ("processor : {thread}\nvendor_id : AuthenticAcme\nmodel name : Acme One\n"
            "physical id : 0\ncore id : {core}\nflags : fpu avx2 fma\n")
K_CACHES = "sys/devices/system/cpu/cpu{thread}/cache/index{index}/{name}"


@pytest.fixture
def root(tmp_path) -> Path:
    """Writes a machine of one core with two threads, one adapter and a charged battery."""
    files = {
        "proc/cpuinfo": "\n".join(K_THREAD.format(thread=t, core=0) for t in (0, 1)),
        "proc/meminfo": "MemTotal:       1024 kB\nMemFree: 1 kB\n",
        "proc/sys/kernel/osrelease": "6.8.0\n",
        "etc/os-release": 'NAME="Acme"\nPRETTY_NAME="Acme 24.04"\n',
        "sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq": "4700000\n",
        "sys/bus/pci/devices/0/class": "0x030000\n",
        "sys/bus/pci/devices/0/vendor": "0x1002\n",
        "sys/bus/pci/devices/0/device": "0x164e\n",
        "sys/bus/pci/devices/0/uevent": "DRIVER=amdgpu\nPCI_ID=1002:164E\n",
        "sys/bus/pci/devices/1/class": "0x020000\n",
        "sys/class/power_supply/BAT0/type": "Battery\n",
        "sys/class/power_supply/BAT0/status": "Full\n",
    }
    for thread in (0, 1):
        for index, (level, size) in enumerate((("1", "32K"), ("3", "2M"))):
            for name, text in (("level", level), ("size", size), ("type", "Unified"),
                               ("shared_cpu_list", "0-1")):
                files[K_CACHES.format(thread=thread, index=index, name=name)] = text
    for relative, text in files.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def test_the_processor_counts_a_shared_core_once(root):
    """Tells threads from cores and keeps the instruction sets worth naming."""
    processor = LinuxMachineProbe(root, "x86_64").read().processor
    assert (processor.name, processor.cores, processor.threads, processor.max_mhz) == (
        "Acme One", 1, 2, 4700)
    assert processor.features == ("avx2", "fma")


def test_a_shared_cache_is_counted_once(root):
    """Counts a cache two threads share one time."""
    assert LinuxMachineProbe(root).read().processor.caches == (Cache(1, 32 << 10), Cache(3, 2 << 20))


def test_the_rest_of_the_machine_is_read(root):
    """Holds the system, the memory, the display adapter alone and the power source."""
    machine = LinuxMachineProbe(root).read()
    assert (machine.system_version, machine.memory_bytes, machine.on_battery) == (
        "Acme 24.04 6.8.0", 1 << 20, False)
    assert machine.adapters == (DisplayAdapter("PCI 1002:164e", "1002", "164e", "amdgpu"),)


def test_an_empty_root_leaves_the_machine_empty(tmp_path):
    """Returns a machine where no file can be read."""
    machine = LinuxMachineProbe(tmp_path).read()
    assert (machine.memory_bytes, machine.adapters, machine.on_battery) == (0, (), None)
