# package_environment.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Assembles the environment a library build runs in."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping, final

#: Set in every nested build, so a library CLI knows a ``<NAME>_PACKAGE`` came from its parent.
K_MARKER = "SUSHISTACK_PACKAGE_NESTED"

#: Carries the consumer's compiler to the library CLI, which honours it over its config.
K_COMPILER = "SUSHISTACK_CXX"

#: Names the folders Python imports from before its own.
K_IMPORT_PATH = "PYTHONPATH"

#: The suffix of the variable that hands a package prefix to a nested build.
K_SUFFIX = "_PACKAGE"


def package_variable(name: str) -> str:
    """Return the variable that hands the prefix of *name* to a nested build."""
    return f"{name.upper()}{K_SUFFIX}"


@final
class PackageEnvironment:
    """Builds the environment of a library build from the parent's and the chosen packages."""

    def __init__(self, base: Mapping[str, str]) -> None:
        """Bind the assembly to the parent environment.

        Args:
            base: The environment the CLI itself runs in.
        """
        self._base = base

    def assemble(self, compiler: str, below: Mapping[str, Path], cli_source: Path, *,
                 pass_compiler: bool = True) -> dict[str, str]:
        """Return the environment for a build against the packages *below*.

        When *pass_compiler* is True (the default for C++ ABI libraries), ``SUSHISTACK_CXX``
        carries *compiler* so the nested build compiles with the consumer's toolchain. When
        *pass_compiler* is False (for ``own_toolchain = true`` C-ABI libraries), ``SUSHISTACK_CXX``
        is removed so the library's own CLI selects its required compiler. Python imports the
        library's CLI from *cli_source*, before the folders the parent names.
        """
        env = {key: value for key, value in self._base.items()
               if not key.upper().endswith(K_SUFFIX)}
        if pass_compiler:
            env[K_COMPILER] = compiler
        else:
            env.pop(K_COMPILER, None)
        env[K_MARKER] = "1"
        env[K_IMPORT_PATH] = os.pathsep.join(
            folder for folder in (str(cli_source), env.get(K_IMPORT_PATH, "")) if folder)
        for name, prefix in below.items():
            env[package_variable(name)] = str(prefix)
        return env
