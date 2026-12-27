# package_rules.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The rules by which a build tree decides how the packages it links are built."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import final

from ...build_purpose import Purpose, PurposeSwitch
from ...build_tree import package_build_type
from .consumer_tree import IConsumerTree
from .package_request import no_gpus

#: The words of ``--sanitize`` the rules tell apart; any other covers the code of the tree alone.
K_NO_SANITIZER = "none"
K_THREAD_SANITIZER = "thread"

#: The package build type of a ThreadSanitizer tree; TSan needs the symbols to name a race.
K_THREAD_PACKAGE_TYPE = "relwithdebinfo"

#: What turns a library's distributed layer on.
K_DISTRIBUTED_OPTIONS = ("--distributed",)

#: The two ways the CLI of a library is asked for ThreadSanitizer.
K_THREAD_BY_FLAG_OPTIONS = ("--sanitize", K_THREAD_SANITIZER)
K_THREAD_BY_TYPE_OPTIONS = ("--type", "tsan")


@final
@dataclass(frozen=True, slots=True)
class PackageRules:
    """Says how the packages of a project's trees are built.

    A CLI declares one with the names of its libraries and hands :meth:`build_type`,
    :meth:`options` and :meth:`gpus` of a tree to ``StackConfig.sushi_packages``.

    Args:
        purpose_switch: Names the libraries that are built for the purpose of the tree.
        distributed: The libraries whose ``build`` takes ``--distributed`` when the tree has it.
        thread_by_flag: The libraries whose ``build`` takes ``--sanitize thread``.
        thread_by_type: The libraries whose ``build`` takes ``--type tsan`` instead.
    """

    purpose_switch: PurposeSwitch
    distributed: tuple[str, ...] = ()
    thread_by_flag: tuple[str, ...] = ()
    thread_by_type: tuple[str, ...] = ()

    def build_type(self, tree: IConsumerTree) -> str:
        """Return the build type the packages of *tree* are built as.

        A ThreadSanitizer tree takes :data:`K_THREAD_PACKAGE_TYPE`; any other takes
        :func:`sushicore.build_tree.package_build_type` of its type and whether it is sanitized.
        """
        if tree.sanitizer == K_THREAD_SANITIZER:
            return K_THREAD_PACKAGE_TYPE
        return package_build_type(tree.build_type, tree.sanitizer not in (None, K_NO_SANITIZER))

    def options(self, tree: IConsumerTree) -> Mapping[str, tuple[str, ...]]:
        """Return the extra ``build`` arguments of each library for *tree*, none for the others.

        TSan cannot see a synchronisation edge that runs through an uninstrumented library, so a
        ThreadSanitizer tree has its libraries built with it. ``--type tsan`` follows the
        ``--type`` the builder already passed.
        """
        options = dict(self.purpose_switch.library_options(tree.purpose))
        if tree.distributed:
            _append(options, self.distributed, K_DISTRIBUTED_OPTIONS)
        if tree.sanitizer == K_THREAD_SANITIZER:
            _append(options, self.thread_by_flag, K_THREAD_BY_FLAG_OPTIONS)
            _append(options, self.thread_by_type, K_THREAD_BY_TYPE_OPTIONS)
        return options

    def gpus(self, tree: IConsumerTree) -> Callable[[], str] | None:
        """Return what names the GPUs of the packages of *tree*.

        A tree for any machine names none, since the libraries then hold the list themselves.
        None lets the resolver ask for the devices of this machine.
        """
        return no_gpus if tree.purpose is Purpose.ANY_MACHINE else None


def _append(options: dict[str, tuple[str, ...]], libraries: tuple[str, ...],
            words: tuple[str, ...]) -> None:
    """Put *words* after the arguments each of *libraries* already has in *options*."""
    for name in libraries:
        options[name] = (*options.get(name, ()), *words)
