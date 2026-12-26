# package_key.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The key that names one built package of a Sushi library."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, final

#: How many hex digits of the digest the short form keeps.
K_SHORT_LENGTH = 12


@final
@dataclass(frozen=True, slots=True)
class PackageKey:
    """The parts that decide whether a built package can serve a consumer.

    Args:
        name: The library's lower-case name.
        source: The hash of the library's source content.
        toolchain: The identity of the SYCL compiler the consumer builds with.
        build_type: The build type, lower case.
        below: The ``(name, digest)`` of each Sushi package this one was built against.
        sycl: The chosen SYCL toolchain and what tells it apart, empty for a library that
            compiles no SYCL.
        environment: The ``(variable, value)`` of each set variable the library's build reads.
        gpus: The GPU architectures its kernels are compiled for, empty when there are none.
    """

    name: str
    source: str
    toolchain: str
    build_type: str
    recipe: str
    inputs: str
    options: tuple[str, ...] = ()
    below: tuple[tuple[str, str], ...] = ()
    sycl: str = ""
    environment: tuple[tuple[str, str], ...] = ()
    gpus: str = ""

    def parts(self) -> dict[str, Any]:
        """Return the parts as plain JSON values, ``below`` sorted by name.

        ``sycl``, ``environment`` and ``gpus`` are parts only when they are set, so a library that
        compiles no SYCL has one key whatever the toolchain and the cards are.
        """
        parts: dict[str, Any] = {
            "name": self.name,
            "source": self.source,
            "toolchain": self.toolchain,
            "build_type": self.build_type,
            "recipe": self.recipe,
            "inputs": self.inputs,
            "options": list(self.options),
            "below": [list(pair) for pair in sorted(self.below)],
        }
        if self.sycl:
            parts["sycl"] = self.sycl
        if self.environment:
            parts["environment"] = [list(pair) for pair in sorted(self.environment)]
        if self.gpus:
            parts["gpus"] = self.gpus
        return parts

    def digest(self) -> str:
        """Return the SHA-256, as hex, of the canonical JSON of the parts."""
        text = json.dumps(self.parts(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def short(self) -> str:
        """Return the first :data:`K_SHORT_LENGTH` hex digits of the digest."""
        return self.digest()[:K_SHORT_LENGTH]
