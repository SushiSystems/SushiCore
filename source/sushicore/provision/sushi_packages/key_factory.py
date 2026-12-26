# key_factory.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Composes the package key of a library from its source, its inputs and its toolchain."""

from __future__ import annotations

from types import MappingProxyType
from typing import Callable, Mapping, final

from .configure_inputs import ConfigureInputs
from .library_node import LibraryNode
from .package_key import PackageKey
from .package_request import PackageRequest
from .source_state import ISourceInspector, describe_source
from .toolchain_choice import ToolchainChoice
from .toolchain_identity import c_abi_identity

#: The recipe name of the library build: tests, examples and benchmarks off.
K_RECIPE = "lean-1"


@final
class KeyFactory:
    """Builds the key of a library for a request."""

    def __init__(self, inspector: ISourceInspector, inputs: ConfigureInputs,
                 identify: Callable[[str], str], version: str,
                 identify_c_abi: Callable[[str], str] = c_abi_identity,
                 environ: Mapping[str, str] = MappingProxyType({})) -> None:
        """Bind the factory to the readers it composes.

        Args:
            inspector: Lists a checkout's files for the source hash.
            inputs: Reads the configure inputs.
            identify: Returns the identity of a compiler path for C++ ABI packages.
            version: The SushiCore version, part of the recipe.
            identify_c_abi: Returns the platform C ABI identity for ``abi = "c"`` packages.
            environ: The environment the library builds run in.
        """
        self._inspector = inspector
        self._inputs = inputs
        self._identify = identify
        self._identify_c_abi = identify_c_abi
        self._environ = environ
        self._recipe = f"{K_RECIPE}+sushicore-{version}"
        self._toolchains: dict[str, str] = {}
        self._c_abis: dict[str, str] = {}

    def toolchain(self, compiler: str) -> str:
        """Return the C++ identity of *compiler*, probed once."""
        if compiler not in self._toolchains:
            self._toolchains[compiler] = self._identify(compiler)
        return self._toolchains[compiler]

    def c_abi(self, compiler: str) -> str:
        """Return the platform C ABI identity of *compiler*, probed once."""
        if compiler not in self._c_abis:
            self._c_abis[compiler] = self._identify_c_abi(compiler)
        return self._c_abis[compiler]

    def toolchain_for(self, node: LibraryNode, compiler: str) -> str:
        """Return the toolchain key component for *node* under *compiler*."""
        return self.c_abi(compiler) if node.abi == "c" else self.toolchain(compiler)

    def sycl_for(self, node: LibraryNode, choice: ToolchainChoice | None) -> str:
        """Return the SYCL key component of *node*: the toolchain, its identity and its compiler's."""
        if choice is None or not node.compiles_sycl:
            return ""
        return ":".join((choice.name, choice.identity, self.toolchain(choice.compiler)))

    def environment_for(self, node: LibraryNode) -> tuple[tuple[str, str], ...]:
        """Return the set variables *node*'s build reads; an empty one counts as unset."""
        return tuple((name, self._environ[name]) for name in node.build_environment
                     if self._environ.get(name))

    def make(self, node: LibraryNode, request: PackageRequest,
             below: tuple[tuple[str, str], ...]) -> PackageKey:
        """Return the key of *node* for *request*, built against the packages *below*."""
        return PackageKey(
            name=node.name,
            source=describe_source(node.checkout, self._inspector, node.package_exclude),
            toolchain=self.toolchain_for(node, request.compiler),
            build_type=request.build_type.lower(),
            recipe=self._recipe,
            inputs=self._inputs.read(node.checkout, request.vcpkg_root, request.triplet),
            options=tuple(request.options.get(node.name, ())),
            below=below,
            sycl=self.sycl_for(node, request.toolchain),
            environment=self.environment_for(node),
            gpus=request.gpus() if node.compiles_sycl else "",
        )
