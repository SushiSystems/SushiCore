# gpu_vendor.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the maker of a display adapter and tells whether it is inside the processor."""

from __future__ import annotations

import re

#: What a GPU inside a processor is named, matched before any card's name.
_PROCESSOR_NAMES = re.compile(
    r"radeon(rx)?vega\d+graphics|radeon(r\d)?graphics|radeon(\d{3}m|80\d0s)"
    r"|intelgraphics|arc(pro)?(\d{3}[tv]|b3\d0|graphics)"
    r"|^(0000:)?00:02\.0.*intel")
#: The names of the processors whose GPU ``lspci`` names after them.
_PROCESSOR_MARKERS = (
    "vegaseries", "vegamobile", "raven", "picasso", "renoir", "lucienne", "cezanne", "barcelo",
    "rembrandt", "mendocino", "phoenix", "hawkpoint", "raphael", "graniteridge", "strix", "krackan",
    "vangogh", "uhdgraphics", "hdgraphics", "iris", "alderlake", "raptorlake", "meteorlake",
    "lunarlake", "arrowlake", "pantherlake", "tigerlake", "cometlake", "coffeelake",
)
#: Name fragments that mark an adapter as a card over the name of any processor.
_CARD_MARKERS = (
    "nvidia", "radeonrx", "rxvega", "radeonpro", "firepro", "instinct", "navi",
    "dg1", "dg2", "battlemage", "irisxemax",
)

#: Vendor keys, each with the name fragments that identify it.
_VENDOR_MARKERS = (
    ("nvidia", ("nvidia", "geforce", "quadro", "tesla")),
    ("amd", ("advancedmicrodevices", "amd/ati", "radeon", "amdinstinct")),
    ("intel", ("intel",)),
)


def _normalise_adapter(line: str) -> str:
    """Return a display-adapter line in lower case without spaces, hyphens and trademark signs."""
    return re.sub(r"[ -]|\((r|tm)\)", "", line.lower())


def is_integrated_adapter(line: str) -> bool:
    """Return True when one display-adapter line names an integrated GPU."""
    name = _normalise_adapter(line)
    if _PROCESSOR_NAMES.search(name):
        return True
    if any(marker in name for marker in _CARD_MARKERS):
        return False
    return any(marker in name for marker in _PROCESSOR_MARKERS)


def adapter_vendor(line: str) -> str | None:
    """Return the vendor key one display-adapter line names, or None."""
    name = _normalise_adapter(line)
    for vendor, markers in _VENDOR_MARKERS:
        if any(marker in name for marker in markers):
            return vendor
    return None
