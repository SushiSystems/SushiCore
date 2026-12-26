# toolkit_environment.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What a build and a program need of an installed toolkit in their environment."""

from __future__ import annotations

import typing
from collections.abc import Mapping
from dataclasses import dataclass

from ..toolchains.sycl_toolchain import SearchFolders


@typing.final
@dataclass(frozen=True, slots=True)
class ToolkitEnvironment:
    """The variables and search folders of one toolkit.

    Args:
        variables: Each variable by name; one the caller already set keeps its value.
        folders: The folders of its programs, which hold the libraries on Windows, and of the
            libraries Linux loads.
    """

    variables: Mapping[str, str]
    folders: SearchFolders
