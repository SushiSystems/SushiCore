# test_gpu_adapter_names.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the adapter names Windows and lspci give for the GPUs of each maker.

A name taken for the wrong class installs a toolkit nobody needs or leaves a card out.
"""

from __future__ import annotations

import pytest

from sushicore.provision import gpu_vendor

pytestmark = pytest.mark.small

K_AMD_LINE = "03:00.0 VGA compatible controller: Advanced Micro Devices, Inc. [AMD/ATI] "
K_INTEL_CARD_LINE = "03:00.0 VGA compatible controller: Intel Corporation "
K_INTEL_CPU_LINE = "00:02.0 VGA compatible controller: Intel Corporation "

K_NVIDIA_CARDS = (
    "NVIDIA GeForce RTX 3080", "NVIDIA GeForce GTX 1060 6GB", "NVIDIA GeForce RTX 5090",
    "NVIDIA RTX 6000 Ada Generation", "NVIDIA A100-SXM4-80GB", "NVIDIA GeForce MX450",
    "Tesla T4", "Quadro P2000", "GeForce GTX 1080 Ti",
    "01:00.0 VGA compatible controller: NVIDIA Corporation GA102 [GeForce RTX 3080] (rev a1)",
    "3b:00.0 3D controller: NVIDIA Corporation GA100 [A100 PCIe 80GB] (rev a1)",
)
K_AMD_CARDS = (
    "AMD Radeon RX 9060 XT", "AMD Radeon RX 7900 XTX", "AMD Radeon RX 6600M",
    "AMD Radeon RX 7700S", "AMD Radeon RX 580", "Radeon RX Vega 64", "Radeon RX Vega",
    "AMD Radeon VII", "AMD Radeon PRO W7900", "AMD Radeon Pro V620", "AMD Radeon AI PRO R9700",
    "AMD Instinct MI210",
    K_AMD_LINE + "Navi 44 [Radeon RX 9060 XT] (rev c0)",
    K_AMD_LINE + "Navi 48 [Radeon RX 9070/9070 XT/9070 GRE] (rev c0)",
    K_AMD_LINE + "Vega 10 XL/XT [Radeon RX Vega 56/64] (rev c1)",
    "41:00.0 Display controller: Advanced Micro Devices, Inc. [AMD/ATI] "
    "Aldebaran/MI200 [Instinct MI210] (rev 02)",
)
K_INTEL_CARDS = (
    "Intel(R) Arc(TM) A770 Graphics", "Intel(R) Arc(TM) A370M Graphics",
    "Intel(R) Arc(TM) B580 Graphics", "Intel(R) Arc(TM) Pro A60 Graphics",
    "Intel(R) Arc(TM) Pro B60 Graphics", "Intel(R) Iris(R) Xe MAX Graphics",
    "Intel(R) Data Center GPU Max 1100", "Intel(R) Data Center GPU Flex 170",
    K_INTEL_CARD_LINE + "DG2 [Arc A770] (rev 08)",
    K_INTEL_CARD_LINE + "Battlemage G21 [Arc B580]",
    "29:00.0 Display controller: Intel Corporation Ponte Vecchio XT (1 Tile) "
    "[Data Center GPU Max 1100] (rev 2f)",
)
K_AMD_IN_THE_PROCESSOR = (
    "AMD Radeon(TM) Graphics", "AMD Radeon Graphics", "AMD Radeon(TM) 610M",
    "AMD Radeon(TM) 780M", "AMD Radeon 780M Graphics", "AMD Radeon(TM) 860M Graphics",
    "AMD Radeon(TM) 890M Graphics", "AMD Radeon(TM) 8060S Graphics",
    "AMD Radeon(TM) Vega 8 Graphics", "AMD Radeon(TM) RX Vega 11 Graphics",
    "AMD Radeon(TM) R7 Graphics",
    K_AMD_LINE + "Raphael (rev c1)", K_AMD_LINE + "Phoenix1 (rev c2)",
    K_AMD_LINE + "Granite Ridge [Radeon Graphics] (rev c1)",
    K_AMD_LINE + "Strix [Radeon 880M / 890M] (rev c1)",
    K_AMD_LINE + "Krackan [Radeon 840M / 860M Graphics] (rev c2)",
    K_AMD_LINE + "Strix Halo [Radeon Graphics / Radeon 8050S Graphics / Radeon 8060S Graphics]",
    K_AMD_LINE + "Cezanne [Radeon Vega Series / Radeon Vega Mobile Series] (rev c8)",
    K_AMD_LINE + "VanGogh [AMD Custom GPU 0405] (rev ae)",
)
K_INTEL_IN_THE_PROCESSOR = (
    "Intel(R) UHD Graphics 770", "Intel(R) Iris(R) Xe Graphics", "Intel(R) HD Graphics 630",
    "Intel(R) Graphics", "Intel(R) Arc(TM) Graphics", "Intel(R) Arc(TM) 140V GPU (16GB)",
    "Intel(R) Arc(TM) 140T GPU (16GB)", "Intel(R) Arc(TM) Pro 130T GPU",
    "Intel(R) Arc(TM) B390 GPU", "Intel(R) Arc(TM) B370 GPU",
    K_INTEL_CPU_LINE + "Raptor Lake-S GT1 [UHD Graphics 770] (rev 04)",
    K_INTEL_CPU_LINE + "Meteor Lake-P [Intel Arc Graphics] (rev 08)",
    K_INTEL_CPU_LINE + "Lunar Lake [Intel Arc Graphics 130V / 140V] (rev 04)",
    K_INTEL_CPU_LINE + "Device a7a0 (rev 04)",
    "0000:" + K_INTEL_CPU_LINE + "Device 46a6 (rev 0c)",
)
K_NO_GPU = (
    "Microsoft Basic Display Adapter", "Microsoft Remote Display Adapter", "VMware SVGA 3D",
    "ASPEED Technology, Inc. ASPEED Graphics Family", "Parsec Virtual Display Adapter",
    "05:00.0 VGA compatible controller: Matrox Electronics Systems Ltd. G200eR2 (rev 01)",
)


def _rows(vendor: str, names: tuple[str, ...]) -> list[tuple[str, str]]:
    """Return each name with its vendor, in the lower case a host reports."""
    return [(name.lower(), vendor) for name in names]


@pytest.mark.parametrize("name, vendor", [
    *_rows("nvidia", K_NVIDIA_CARDS), *_rows("amd", K_AMD_CARDS), *_rows("intel", K_INTEL_CARDS)])
def test_a_card_is_named_as_one_of_its_maker(name, vendor):
    """Its toolkit is installed and kernels are compiled for it."""
    assert gpu_vendor.adapter_vendor(name) == vendor
    assert gpu_vendor.is_integrated_adapter(name) is False


@pytest.mark.parametrize("name, vendor", [
    *_rows("amd", K_AMD_IN_THE_PROCESSOR), *_rows("intel", K_INTEL_IN_THE_PROCESSOR)])
def test_a_gpu_inside_the_processor_is_no_card(name, vendor):
    """Beside a card it is off until a person turns it on."""
    assert gpu_vendor.adapter_vendor(name) == vendor
    assert gpu_vendor.is_integrated_adapter(name) is True


@pytest.mark.parametrize("name", [name.lower() for name in K_NO_GPU])
def test_a_display_only_adapter_names_no_maker(name):
    """The machine is treated as one without a GPU."""
    assert gpu_vendor.adapter_vendor(name) is None
