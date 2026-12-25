# clean_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The `clean` command every CLI declares: it lists build trees and removes them only on `--yes`.

The reasoning is in docs/architecture/OVERVIEW.md, section `clean_command`. This module takes no
`from __future__ import annotations`: Typer reads the command's annotations when it is declared.
"""

import inspect
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional, Protocol

from .build_tree import tree_dir
from .provision.config import K_DEFAULT_TOOLCHAIN
from .toolchain_tree import toolchain_base, toolchain_folder
from .tree_variants import TreeVariants

if TYPE_CHECKING:
    import typer

K_YES_FLAG = "--yes"
K_YES_SHORT_FLAG = "-y"
K_REFUSED_EXIT_CODE = 2
K_NO_VARIANTS = TreeVariants()


class CleanConsole(Protocol):
    """The console lines the command prints."""

    def header(self, title: str) -> None:
        """Prints a section header."""

    def info(self, text: str) -> None:
        """Prints an information line."""

    def error(self, text: str) -> None:
        """Prints an error line."""


class CleanDriver(Protocol):
    """What removes one build tree; it may also tell, as `tree_exists`, whether a tree is there."""

    def clean_tree(self, build_dir: Path) -> None:
        """Removes *build_dir*, or raises when something of it remains."""


class CleanTarget(Protocol):
    """What the command acts on: a checkout, where it prints and what removes a tree."""

    root: Path
    console: CleanConsole
    driver: CleanDriver


@dataclass(frozen=True)
class CleanExtra:
    """A selection of folders that one flag of the command stands for, instead of the trees.

    Args:
        flag: The flag that selects them, such as ``--predictions``.
        help: What the flag selects, one sentence.
        folders: Returns the folders the flag stands for, from what the command acts on.
    """

    flag: str
    help: str
    folders: Callable[[CleanTarget], Sequence[Path]]


@dataclass(frozen=True)
class ToolchainTrees:
    """The SYCL toolchains a CLI builds with, each in trees of its own.

    Args:
        names: Every toolchain a tree can be built with.
        chosen: Returns the one the settings choose, from what the command acts on.
    """

    names: Sequence[str]
    chosen: Callable[[CleanTarget], str]


def _named_with(named: Mapping[str, Callable[[Path], Sequence[Path]]],
                toolchain: str) -> dict[str, Callable[[Path], list[Path]]]:
    """Returns the functions of *named*, each giving its folders as *toolchain* names them."""
    return {name: lambda root, folders=folders: [
        folder.with_name(toolchain_folder(folder.name, toolchain)) for folder in folders(root)]
        for name, folders in named.items()}


def select_trees(
    root: Path, names: Mapping[Optional[str], str], build_types: Sequence[str], *,
    types: Sequence[str] = (), sanitizers: Sequence[str] = (),
    type_trees: Optional[Mapping[str, str]] = None,
    named: Optional[Mapping[str, Callable[[Path], Sequence[Path]]]] = None,
    exists: Callable[[Path], bool] = Path.is_dir,
    variants: TreeVariants = K_NO_VARIANTS, features: Sequence[str] = (),
) -> list[Path]:
    """Returns the existing build trees under *root* that the filters select.

    A tree is `build/<name>-<type>`. *types* picks build types of the plain tree, *sanitizers*
    picks the trees of those sanitizers in every build type or in *types*, and no filter picks
    every tree, the trees of every feature of *variants* included. *features* moves each
    filter to the trees built with those features. A type of *type_trees* names one folder of `build/` outright, and a type of
    *named* names the folders its function returns.

    Args:
        names: The tree name of each sanitizer, ``None`` for the plain tree.
        build_types: Every build type of the plain tree and the sanitizer trees.
        types: Types to select; every tree when empty and no sanitizer is given.
        sanitizers: Sanitizers to select; the plain tree when only *types* is given.
        type_trees: The folder of `build/` that a type names outright, such as an ASan type that
            builds in `asan-release`.
        named: The folders each named type selects, from the checkout's root, for a CLI whose
            `--type` names a tree and not a build type.
        exists: Tells whether a tree is there; the disk unless the driver knows trees of its own.
        variants: The features a tree of the CLI can be built with.
        features: The words of the features to select.
    """
    type_trees = type_trees or {}
    named = named or {}
    lowered = [name.lower() for name in types]
    candidates: list[Path] = []
    if sanitizers:
        chosen = [name for name in lowered if name in build_types] or list(build_types)
        candidates = [variants.directory(root, names[key], build_type, features)
                      for key in sanitizers for build_type in chosen]
    elif lowered:
        for name in lowered:
            if name in named:
                candidates += named[name](root)
            elif name in type_trees:
                candidates.append(root / "build" / variants.folder(type_trees[name], features))
            else:
                candidates.append(variants.directory(root, names[None], name, features))
    elif features:
        candidates = [variants.directory(root, names[None], build_type, features)
                      for build_type in build_types]
    else:
        for chosen_words in variants.selections():
            candidates += [variants.directory(root, tree, build_type, chosen_words)
                           for tree in names.values() for build_type in build_types]
            candidates += [root / "build" / variants.folder(folder, chosen_words)
                           for folder in type_trees.values()]
        candidates += [folder for selection in named.values() for folder in selection(root)]
    found: list[Path] = []
    for tree in candidates:
        if exists(tree) and tree not in found:
            found.append(tree)
    return found


def _exists_of(driver: CleanDriver) -> Callable[[Path], bool]:
    """Returns the driver's own `tree_exists` when it has one, else a look at the disk."""
    probe = getattr(driver, "tree_exists", None)
    return probe if callable(probe) else Path.is_dir


def _toolchains_selected(toolchains: Optional[ToolchainTrees], target: CleanTarget,
                         asked: Optional[str], narrowed: bool) -> list[str]:
    """Returns the toolchains whose trees one call of the command looks at.

    Args:
        asked: The value of ``--toolchain``, or None.
        narrowed: Whether another filter is given, which then stands for the trees ``build`` uses.
    """
    if toolchains is None:
        return [K_DEFAULT_TOOLCHAIN]
    if asked is not None:
        return [asked]
    return [toolchains.chosen(target)] if narrowed else list(toolchains.names)


def clean_trees(target: CleanTarget, trees: Sequence[Path], *, yes: bool) -> int:
    """Lists *trees* and removes them when *yes*; returns the exit code.

    Without *yes* nothing is removed and the code is `K_REFUSED_EXIT_CODE`, so a script that
    expected the trees gone sees that they are not.
    """
    console = target.console
    if not trees:
        console.info("No build tree to remove.")
        return 0
    console.info("Removing these build trees:" if yes else "These build trees would be removed:")
    for tree in trees:
        console.info(f"  {tree}  ({_size_text(tree_size(tree))})")
    if not yes:
        console.error(f"Nothing was removed. Add {K_YES_FLAG} to remove them.")
        return K_REFUSED_EXIT_CODE
    for tree in trees:
        target.driver.clean_tree(tree)
    return 0


def tree_size(tree: Path) -> int:
    """Returns the bytes of the files under *tree*; a file that cannot be read counts as none."""
    total = 0
    pending = [tree]
    while pending:
        try:
            with os.scandir(pending.pop()) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(Path(entry.path))
                    else:
                        total += entry.stat(follow_symlinks=False).st_size
        except OSError:
            continue
    return total


def _size_text(size: int) -> str:
    """Returns *size* in the largest binary unit that keeps it above one, such as ``2.3 GiB``."""
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TiB"


def register_clean_command(
    app: "typer.Typer", resolve: Callable[["typer.Context"], CleanTarget], *,
    program: str, panel: str, names: Mapping[Optional[str], str], build_types: Sequence[str],
    type_trees: Optional[Mapping[str, str]] = None, whole_build: bool = False,
    with_all: Optional[Callable[[CleanTarget], Sequence[Path]]] = None,
    extra: Optional[CleanExtra] = None,
    named: Optional[Mapping[str, Callable[[Path], Sequence[Path]]]] = None,
    variants: TreeVariants = K_NO_VARIANTS, toolchains: Optional[ToolchainTrees] = None,
) -> None:
    """Adds ``clean`` to *app*.

    Args:
        app: The application to add the command to.
        resolve: Returns what the command acts on, from the command's context.
        program: The command the user types, for the examples.
        panel: The help panel the command is listed under.
        names: The tree name of each sanitizer, ``None`` for the plain tree.
        build_types: Every build type the CLI builds, such as ``debug`` and ``release``.
        type_trees: The types that name a folder of `build/` outright, as ``asan`` names
            ``asan-release`` for a CLI whose ``--type`` also picks a sanitizer.
        whole_build: Offers ``--all``, which selects the whole `build/` folder: every tree, the
            gate's state and the generated files beside them.
        with_all: Returns the folders a clean that no filter narrows removes beside the trees,
            such as an assembled package folder outside `build/`.
        extra: Offers one more flag, which selects its own folders instead of the trees, such as
            the evaluation output a clean of the build must never take.
        named: The types that name a tree and not a build type, each with the folders it selects
            from the checkout's root with the default toolchain, for a CLI whose ``--type`` picks a
            tree.
        variants: The features a tree of the CLI can be built with; each is offered as the flag
            of its word, which selects the trees built with it.
        toolchains: The SYCL toolchains of the CLI, offered as ``--toolchain``. A filter without
            it selects trees of the toolchain the settings choose, as ``build`` does.
    """
    import enum

    import typer

    type_trees = dict(type_trees or {})
    sanitizers = [key for key in names if key is not None]
    # Typer offers an enum as a choice, so no click import is needed: `--label` does the same.
    named = dict(named or {})
    type_choice = enum.Enum(
        "BuildTypeChoice", {name: name for name in [*build_types, *type_trees, *named]}, type=str)
    sanitizer_choice = enum.Enum("SanitizerChoice", {name: name for name in sanitizers}, type=str)
    toolchain_choice = enum.Enum(
        "ToolchainChoice", {name: name for name in (toolchains.names if toolchains else ())},
        type=str)
    sample = next(iter([*build_types, *type_trees, *named]), None)
    by_type = (f"\n{program} clean --type {sample} {K_YES_FLAG}  # Remove the {sample} tree only"
               if sample else "")

    flag_words = {f"feature_{index}": feature.word
                  for index, feature in enumerate(variants.features)}

    def with_feature_flags(command: Callable[..., None]) -> Callable[..., None]:
        """Declares one flag per feature on *command*, which takes them as keywords."""
        signature = inspect.signature(command)
        fixed = [parameter for parameter in signature.parameters.values()
                 if parameter.kind is not inspect.Parameter.VAR_KEYWORD]
        flags = [inspect.Parameter(
            name, inspect.Parameter.KEYWORD_ONLY, annotation=bool,
            default=typer.Option(False, f"--{word}",
                                 help=f"Select the trees built with --{word}."))
            for name, word in flag_words.items()]
        command.__signature__ = signature.replace(parameters=[*fixed, *flags])
        command.__annotations__ = {
            **{key: value for key, value in command.__annotations__.items() if key != "features"},
            **{name: bool for name in flag_words}}
        return command

    @app.command(
        "clean",
        rich_help_panel=panel,
        epilog=f"{program} clean  # List every build tree, remove none\n"
               f"{program} clean {K_YES_FLAG}  # Remove every build tree" + by_type,
    )
    @with_feature_flags
    def clean(
        ctx: typer.Context,
        type: Optional[list[type_choice]] = typer.Option(
            None, "--type", "-t", case_sensitive=False,
            help="Select the tree of this type, repeatable. None selects every tree."),
        sanitize: Optional[list[sanitizer_choice]] = typer.Option(
            None, "--sanitize", case_sensitive=False, hidden=not sanitizers,
            help="Select the trees of this sanitizer, repeatable."),
        toolchain: Optional[toolchain_choice] = typer.Option(
            None, "--toolchain", case_sensitive=False, hidden=toolchains is None,
            help="Select the trees built with this SYCL toolchain. Another filter without it "
                 "selects those of the chosen toolchain."),
        everything: bool = typer.Option(
            False, "--all", hidden=not whole_build,
            help="Select the whole build folder: every tree, the gate's state and the "
                 "generated files. Takes no other filter."),
        selected_extra: bool = typer.Option(
            False, extra.flag if extra else "--extra", hidden=extra is None,
            help=(extra.help if extra else "")
            + " Takes no other filter."),
        yes: bool = typer.Option(
            False, K_YES_FLAG, K_YES_SHORT_FLAG,
            help="Remove the trees. Without it the command only lists them."),
        **features: bool,
    ) -> None:
        """List the build trees a filter selects, and remove them only with --yes."""
        chosen_words = [word for name, word in flag_words.items() if features.get(name)]
        narrowed = bool(type or sanitize or chosen_words)
        if everything and (not whole_build or narrowed or toolchain):
            raise typer.BadParameter(
                "--all selects the whole build folder and takes no other filter."
                if whole_build else f"{program} clean has no --all.")
        if selected_extra and (extra is None or narrowed or everything or toolchain):
            raise typer.BadParameter(
                f"{extra.flag} takes no other filter." if extra
                else f"{program} clean has no such flag.")
        target = resolve(ctx)
        target.console.header("Project Clean")
        present = _exists_of(target.driver)
        if selected_extra:
            trees = [folder for folder in extra.folders(target) if present(folder)]
        elif everything:
            trees = [target.root / "build"] if present(target.root / "build") else []
        else:
            trees = []
            for built_with in _toolchains_selected(
                    toolchains, target, toolchain.value if toolchain else None, narrowed):
                trees += [tree for tree in select_trees(
                    target.root,
                    {key: toolchain_base(name, built_with) for key, name in names.items()},
                    build_types, types=[choice.value for choice in type or ()],
                    sanitizers=[choice.value for choice in sanitize or ()],
                    type_trees={key: toolchain_folder(folder, built_with)
                                for key, folder in type_trees.items()},
                    named=_named_with(named, built_with), exists=present, variants=variants,
                    features=chosen_words)
                    if tree not in trees]
            if with_all is not None and not narrowed and not toolchain:
                trees += [folder for folder in with_all(target)
                          if present(folder) and folder not in trees]
        raise typer.Exit(clean_trees(target, trees, yes=yes))
