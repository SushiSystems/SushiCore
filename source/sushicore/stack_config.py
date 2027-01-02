# stack_config.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Resolves the toolchain of a module that consumes the shared dependency tree.

The reasoning is in the overview document in the version history, section `stack_config`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, fields
from functools import cache, partial
from pathlib import Path
from typing import Callable, ClassVar, Collection, Mapping

from . import deps_fragment
from .devices import DeviceSelection, KernelTargets, read_targets, targets_of
from .layered_toml import has_marker, resolve_env_path, walk_up
from .link_pointer import read_link
from .provision import home as provision_home
from .provision import sushi_sources
from .provision.sushi_packages import (
    PackageRequest, PackageResolver, PackageSet, ToolchainChoice, default_resolver,
)
from .provision.dependency_home import DEFAULT_HOME, DependencyHome
from .provision.machine_devices import machine_selection
from .provision.module_manifest import fragment_path
from .provision.config import ProvisionSettings
from .provision.toolchain_toolkits import ToolchainToolkits
from .provision.toolchains.building.llvm_bundle import bundle_root
from .provision.toolchains.registry import DEFAULT_REGISTRY, ToolchainRegistry
from .provision.toolchains.sycl_toolchain import SYCLToolchain
from .provision.toolchains.toolchain_search import ToolchainSearch


@dataclass
class StackConfig(ProvisionSettings):
    """A module config that resolves its toolchain from the shared tree.

    Subclasses declare their sibling checkouts as fields. Everything below is
    the same for all of them.
    """

    #: The fragment below the project root when a subclass names one; None reads the module's manifest.
    fragment: ClassVar[str | None] = None

    #: The home whose dependency root the module reads; a subclass names its own, the deprecated default home otherwise.
    home: ClassVar[DependencyHome] = DEFAULT_HOME

    #: The SYCL toolchains the setting ``toolchain`` chooses from.
    registry: ClassVar[ToolchainRegistry] = DEFAULT_REGISTRY

    #: The compiler the build above hands down; empty outside a nested build. It outranks ``cxx``.
    stack_cxx: str = ""

    #: The GPU architectures the build above hands down; empty outside a nested build.
    stack_gpus: str = ""

    def sibling_dir(self, root: Path, name: str, configured: str = "") -> Path:
        """Resolve a sibling module checkout.

        @param root       This module's project root.
        @param name       The sibling's directory name, e.g. ``"sushiruntime"``.
        @param configured An explicit override from config or environment.
        @return ``configured`` if set, else ``<root>/../<name>`` -- the same
                default the module's cmake uses, and the workspace layout.
        """
        if configured:
            return Path(self.expand(configured)).resolve()
        return (root / ".." / name).resolve()

    def locate_sibling(self, root: Path, name: str) -> Path | None:
        """Return the checkout of the Sushi library *name*, or None when there is none.

        The order is ``<NAME>_DIR``, the sibling ``../<name>``, then the copy
        ``setup`` fetched at the version the fragment pins.

        @param root This module's project root.
        @param name The library's directory name, e.g. ``"sushiruntime"``.
        """
        found = self.resolve_sushi(root, name)
        return found.path if found is not None else None

    def sushi_pins(self, root: Path) -> list[deps_fragment.SushiPin]:
        """Return the pins of this module's fragment, none when it has no fragment.

        @param root This module's project root.
        """
        return deps_fragment.pins_at(root / (self.fragment or fragment_path(root)))

    def resolve_sushi(self, root: Path, name: str) -> sushi_sources.ResolvedSource | None:
        """Return the checkout of the Sushi library *name* and where it was found.

        @param root This module's project root.
        @param name The library's directory name.
        """
        versions = {pin.name: pin.version for pin in self.sushi_pins(root)}
        configured = getattr(self, f"{name}_dir", "")
        return sushi_sources.resolve(root, name, versions.get(name, ""),
                                     self.expand(configured) if configured else "",
                                     home=self.home)

    def sushi_definitions(self, root: Path, packaged: PackageSet | None = None) -> list[str]:
        """Return ``-D<NAME>_DIR=<path>`` for each pinned Sushi library that resolves.

        A library in *packaged* is consumed as a built package and is skipped, as is one the
        package set left out. The CLI hands these to the CMake configure.

        Args:
            root: This module's project root.
            packaged: The packages :meth:`sushi_packages` resolved, or None.
        """
        skipped = ({*packaged.names(), *packaged.left_out}
                   if packaged is not None else set())
        definitions = []
        for pin in self.sushi_pins(root):
            found = self.resolve_sushi(root, pin.name)
            if found is not None and pin.name not in skipped:
                variable = sushi_sources.directory_variable(pin.name)
                definitions.append(f"-D{variable}={found.path}")
        return definitions

    def sushi_packages(self, root: Path, build_type: str,
                       options: Mapping[str, tuple[str, ...]] | None = None,
                       report: Callable[[str], None] = print,
                       warn: Callable[[str], None] = print,
                       compiler: str = "",
                       libraries: Collection[str] | None = None,
                       assemble: Callable[..., PackageResolver] | None = None,
                       gpus: Callable[[], str] | None = None) -> PackageSet:
        """Return a built package of every Sushi library this module's chain links, or of *libraries*.

        A package that the store lacks is built through the library's own CLI.

        Args:
            build_type: The build type of this configure, such as ``release``.
            report: Receives one line per library.
            libraries: The libraries to resolve, with what each depends on; None resolves all.
            gpus: Names the GPU architectures the packages hold kernels for; the text of
                :meth:`kernel_targets` when None.
        """
        vcpkg = self.resolved_vcpkg(root)
        configured = {item.name[:-len("_dir")]: self.expand(getattr(self, item.name))
                      for item in fields(self)
                      if item.name.endswith("_dir") and getattr(self, item.name)}
        request = PackageRequest(
            owner=root.name.lower(), root=root, compiler=compiler or self.resolved_compiler(root),
            build_type=build_type, options=dict(options or {}), configured=configured,
            fragment=self.fragment or fragment_path(root), vcpkg_root=Path(vcpkg) if vcpkg else None,
            triplet=self.vcpkg_triplet, libraries=libraries,
            toolchain=self.toolchain_choice(root),
            gpus=cache(gpus or (lambda: self.kernel_targets(warn).text())))
        cmake = self.expand(self.cmake_exe) if self.cmake_exe else "cmake"
        build = assemble or partial(default_resolver, home=self.home)
        return build(self.package_keep, report, warn, cmake=cmake).resolve(request)

    def chosen_devices(self, warn: Callable[[str], None] = print) -> DeviceSelection:
        """Return the devices of this machine with their levels.

        Args:
            warn: Takes one line for the person when the stored choice cannot be read.
        """
        return machine_selection(self.platform, warn).read()

    def kernel_targets(self, warn: Callable[[str], None] = print) -> KernelTargets:
        """Return the GPU architectures a build compiles for.

        The build above states them for a nested build. Otherwise they are those of the devices at
        ``build`` or above that a toolkit here serves.

        Args:
            warn: Takes one line for each maker whose GPUs are left out.
        """
        if self.stack_gpus:
            return read_targets(self.stack_gpus)
        targets = targets_of(self.chosen_devices(warn),
                             ToolchainToolkits(lambda: self, registry=self.registry))
        for line in targets.warnings():
            warn(line)
        return targets

    def standalone_deps_dir(self, root: Path) -> Path:
        """Return the machine's dependency root.

        Deprecated: nothing reads this any more; :meth:`dependency_roots` is the
        search order. It stays one release for subclasses that still call it.
        """
        del root
        return provision_home.root(home=self.home)

    def workspace_home(self, root: Path) -> Path | None:
        """The SushiStack workspace root, or None when standalone.

        ``SUSHISTACK_HOME`` wins; then the module's ``[link]`` pointer; otherwise
        a walk up from *root* for the ``.sushistack`` marker.
        """
        home = resolve_env_path("SUSHISTACK_HOME")
        if home:
            return home
        linked = read_link(root / "cli")
        if linked is not None:
            return linked
        return walk_up(root, has_marker(".sushistack"))

    # Historical name kept so existing call sites and diagnostics keep working.
    sushistack_home = workspace_home

    def dependency_roots(self, root: Path) -> list[Path]:
        """Return every dependency tree this build may resolve from, first match wins.

        ``SUSHISTACK_DEPS_DIR`` is the only root when set. Otherwise the
        workspace's own tree comes first when the module sits in or is linked to
        one, then the machine root and the legacy trees beside it.
        """
        override = os.environ.get("SUSHISTACK_DEPS_DIR")
        if override:
            return [Path(self.expand(override))]
        roots: list[Path] = []
        workspace = self.workspace_home(root)
        if workspace:
            roots.append((workspace / "dependencies").resolve())
        for candidate in provision_home.search_roots(home=self.home):
            if candidate not in roots:
                roots.append(candidate)
        return roots

    def deps_dir(self, root: Path) -> Path:
        """Return the first of :meth:`dependency_roots`."""
        return self.dependency_roots(root)[0]

    def sycl_toolchain(self) -> SYCLToolchain:
        """Return the toolchain the setting ``toolchain`` chooses.

        Raises:
            UnknownToolchainError: The setting names none; the message lists the names there are.
        """
        return self.registry.building(self.toolchain)

    def toolchain_search(self, root: Path) -> ToolchainSearch:
        """Return the search for toolchain files over :meth:`dependency_roots`."""
        return ToolchainSearch(self, self.dependency_roots(root))

    def toolchain_choice(self, root: Path) -> ToolchainChoice:
        """Return the chosen toolchain as the packages below this module need to know it."""
        toolchain, search = self.sycl_toolchain(), self.toolchain_search(root)
        return ToolchainChoice(toolchain.name, toolchain.compiler(search),
                               toolchain.identity(search), toolchain.settings(search))

    def bundled_llvm_root(self, root: Path) -> Path | None:
        """Return the intel/llvm bundle holding a clang++, or None when there is none.

        An explicit ``llvm_root`` wins when its clang++ exists; otherwise the first bundle
        below :meth:`dependency_roots`.
        """
        return bundle_root(self.toolchain_search(root))

    def bundled_clang(self, root: Path) -> str:
        """The bundled clang++ under the shared toolchain, or '' if absent."""
        bundle = self.bundled_llvm_root(root)
        if bundle is None:
            return ""
        return str(bundle / "bin" / ("clang++.exe" if self.is_windows else "clang++"))

    def resolved_compiler(self, root: Path) -> str:
        """The compiler to drive the build: the build above's, the pinned one, the toolchain's."""
        if self.stack_cxx or self.cxx:
            return self.expand(self.stack_cxx or self.cxx)
        return self.sycl_toolchain().compiler(self.toolchain_search(root))

    def resolved_vcpkg(self, root: Path) -> str:
        """The vcpkg root: explicit, then the first tree a dependency root holds, else ''.

        A config that sets ``use_vcpkg`` to false resolves none, whatever tree is present: the hub's
        defaults turn vcpkg off on Linux, where apt holds the libraries.
        """
        if self.use_vcpkg is False:
            return ""
        if self.vcpkg_root:
            return self.expand(self.vcpkg_root)
        for tree in self.dependency_roots(root):
            if (tree / "vcpkg").is_dir():
                return str(tree / "vcpkg")
        return ""
