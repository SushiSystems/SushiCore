# front_end_bundle.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Provides the clang++ that compiles SushiSYCL's kernels, from the intel/llvm bundle."""

from __future__ import annotations

import dataclasses
import typing
from collections.abc import Callable
from pathlib import Path

from ..home import search_roots
from ..install_context import InstallContext
from ..target import target_of
from .building.llvm_bundle import K_BUNDLE_FOLDERS, bundle_root
from .compiler_identity import read_clang_major
from .intel_llvm import INTEL_LLVM
from .stamp import toolchains_dir
from .toolchain import Toolchain, ToolchainEnv
from .toolchain_search import ToolchainSearch

#: The first clang that compiles SushiSYCL's kernels; its headers refuse an older one.
K_FRONT_END_MINIMUM = 23


@typing.final
class FrontEndBundle:
    """Finds a bundle whose clang is new enough, and installs or replaces one when none is.

    Args:
        bundle: Installs the bundle.
        clang_major: Reads the major version of a clang.
    """

    def __init__(self, bundle: Toolchain = INTEL_LLVM,
                 clang_major: Callable[[Path], int | None] = read_clang_major) -> None:
        """Store the installer and the version reader."""
        self._bundle = bundle
        self._clang_major = clang_major

    def provide(self, ctx: InstallContext, env: ToolchainEnv) -> Path | None:
        """Return a clang++ that is new enough and record its bundle as ``llvm_root``.

        A bundle a person named is never replaced.

        Returns:
            None when there is none; the console of *env* has the reason.
        """
        search = ToolchainSearch(ctx.cfg, search_roots(home=ctx.home))
        found = bundle_root(search)
        clang = Path("bin") / target_of(ctx.cfg).clang_executable
        is_named = found is not None and found == search.configured(ctx.cfg.llvm_root) and (
            found.resolve() != self._own_folder(ctx).resolve())
        is_usable = found is not None and self._is_new_enough(found / clang)
        if found is not None and is_usable and (is_named or not ctx.refresh_toolchains):
            ctx.resolved_paths["llvm_root"] = str(found)
            return found / clang
        if is_named:
            env.console.error(f"llvm_root names {found}, which holds no clang "
                              f"{K_FRONT_END_MINIMUM} or later. SushiSYCL needs one: name it, or "
                              "remove the setting and run setup again.")
            return None
        if found is not None and not is_usable:
            env.console.info(f"{found} holds no clang {K_FRONT_END_MINIMUM} or later, which "
                             "SushiSYCL needs; the pinned bundle replaces it.")
        return self._install(ctx, env, clang, refresh=found is not None)

    @staticmethod
    def _own_folder(ctx: InstallContext) -> Path:
        """Return the folder the bundle's installer writes to."""
        return toolchains_dir(home=ctx.home) / K_BUNDLE_FOLDERS[0]

    def _install(self, ctx: InstallContext, env: ToolchainEnv, clang: Path, *,
                 refresh: bool) -> Path | None:
        """Run the bundle's installer and return its clang++, or None when it cannot be used.

        Args:
            clang: The compiler's path below the bundle.
            refresh: Whether a bundle that is there is replaced.
        """
        self._bundle.install(dataclasses.replace(ctx, refresh_toolchains=refresh), env)
        root = ctx.resolved_paths.get("llvm_root")
        if root is None:
            env.console.error("SushiSYCL compiles through the clang++ of the intel/llvm bundle, "
                              "which was not installed.")
            return None
        if ctx.dry_run or self._is_new_enough(Path(root) / clang):
            return Path(root) / clang
        env.console.error(f"{root} holds no clang {K_FRONT_END_MINIMUM} or later, which SushiSYCL "
                          "needs.")
        return None

    def _is_new_enough(self, clang: Path) -> bool:
        """Return whether *clang* compiles SushiSYCL's kernels."""
        major = self._clang_major(clang)
        return major is not None and major >= K_FRONT_END_MINIMUM
