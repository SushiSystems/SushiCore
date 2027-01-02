# clean_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The `clean` command every CLI declares: it lists build trees and removes them only on `--yes`.

The reasoning is in the overview document in the version history, section `clean_command`. This module takes no
`from __future__ import annotations`: Typer reads the command's annotations when it is declared.
"""

import inspect
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional, Protocol

from .compiler_name import K_COMPILER_NAMES
from .deprecated_name import warn_deprecated
from .former_tree_catalog import former_catalog
from .tree_catalog import TreeCatalog, TreeKind
from .tree_name import K_BUILD_FOLDER
from .tree_size import size_text, tree_size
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


def tree_folders(root: Path, kinds: Sequence[TreeKind], compilers: Sequence[str],
                 exists: Callable[[Path], bool] = Path.is_dir) -> list[Path]:
    """Returns the build trees under *root* that are of one of *kinds* and *compilers*.

    A tree under its former name is found beside the ones of the names of today.

    Args:
        exists: Tells whether a tree is there; the disk unless the driver knows trees of its own.
    """
    found: list[Path] = []
    for compiler in compilers:
        for name in (kind.built_with(compiler) for kind in kinds):
            for folder in (name.folder, *name.former):
                tree = root / K_BUILD_FOLDER / folder
                if tree not in found and exists(tree):
                    found.append(tree)
    return found


def _exists_of(driver: CleanDriver) -> Callable[[Path], bool]:
    """Returns the driver's own `tree_exists` when it has one, else a look at the disk."""
    probe = getattr(driver, "tree_exists", None)
    return probe if callable(probe) else Path.is_dir


def _compilers_selected(toolchains: Optional[ToolchainTrees], target: CleanTarget,
                        asked: Optional[str], narrowed: bool) -> Sequence[str]:
    """Returns the compilers whose trees one call of the command looks at.

    Args:
        asked: The value of ``--toolchain``, or None.
        narrowed: Whether another filter is given, which then stands for the trees ``build`` uses.
    """
    if toolchains is None:
        return K_COMPILER_NAMES
    if asked is not None:
        return [asked]
    return [toolchains.chosen(target)] if narrowed else toolchains.names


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
        console.info(f"  {tree}  ({size_text(tree_size(tree))})")
    if not yes:
        console.error(f"Nothing was removed. Add {K_YES_FLAG} to remove them.")
        return K_REFUSED_EXIT_CODE
    for tree in trees:
        target.driver.clean_tree(tree)
    return 0


def register_clean_command(
    app: "typer.Typer", resolve: Callable[["typer.Context"], CleanTarget], *,
    program: str, panel: str, catalog: Optional[TreeCatalog] = None, whole_build: bool = False,
    with_all: Optional[Callable[[CleanTarget], Sequence[Path]]] = None,
    extra: Optional[CleanExtra] = None, toolchains: Optional[ToolchainTrees] = None,
    names: Optional[Mapping[Optional[str], str]] = None, build_types: Sequence[str] = (),
    type_trees: Optional[Mapping[str, str]] = None,
    named: Optional[Mapping[str, Callable[[Path], Sequence[Path]]]] = None,
    variants: TreeVariants = K_NO_VARIANTS,
) -> None:
    """Adds ``clean`` to *app*.

    Args:
        app: The application to add the command to.
        resolve: Returns what the command acts on, from the command's context.
        program: The command the user types, for the examples.
        panel: The help panel the command is listed under.
        catalog: Every kind of tree the CLI makes. Its types and sanitizers are the choices of
            ``--type`` and ``--sanitize``, and each of its features is offered as a flag.
        whole_build: Offers ``--all``, which selects the whole `build/` folder: every tree, the
            gate's state and the generated files beside them.
        with_all: Returns the folders a clean that no filter narrows removes beside the trees,
            such as an assembled package folder outside `build/`.
        extra: Offers one more flag, which selects its own folders instead of the trees, such as
            the evaluation output a clean of the build must never take.
        toolchains: The SYCL toolchains of the CLI, offered as ``--toolchain``. A filter without
            it selects trees of the toolchain the settings choose, as ``build`` does.
        names: Deprecated with the four after it: tables of the former tree names, which
            :func:`~sushicore.former_tree_catalog.former_catalog` reads when *catalog* is None.
        build_types: Deprecated.
        type_trees: Deprecated.
        named: Deprecated.
        variants: Deprecated.
    """
    import enum

    import typer

    if catalog is None:
        warn_deprecated("register_clean_command without catalog=", "passing catalog=")
        catalog = former_catalog(names or {}, build_types, type_trees or {}, named or {}, variants)
    sanitizers = list(catalog.sanitizers)
    # Typer offers an enum as a choice, so no click import is needed: `--label` does the same.
    type_choice = enum.Enum("BuildTypeChoice", {name: name for name in catalog.types}, type=str)
    sanitizer_choice = enum.Enum("SanitizerChoice", {name: name for name in sanitizers}, type=str)
    toolchain_choice = enum.Enum(
        "ToolchainChoice", {name: name for name in (toolchains.names if toolchains else ())},
        type=str)
    sample = next(iter(catalog.types), None)
    by_type = (f"\n{program} clean --type {sample} {K_YES_FLAG}  # Remove the {sample} tree only"
               if sample else "")

    by_parameter = {f"feature_{index}": feature
                    for index, feature in enumerate(catalog.variants.features)}

    def with_feature_flags(command: Callable[..., None]) -> Callable[..., None]:
        """Declares one flag per feature on *command*, which takes them as keywords."""
        signature = inspect.signature(command)
        fixed = [parameter for parameter in signature.parameters.values()
                 if parameter.kind is not inspect.Parameter.VAR_KEYWORD]
        flags = [inspect.Parameter(
            name, inspect.Parameter.KEYWORD_ONLY, annotation=bool,
            default=typer.Option(False, f"--{feature.word}",
                                 help=f"Select the trees built with {feature.spelled}."))
            for name, feature in by_parameter.items()]
        command.__signature__ = signature.replace(parameters=[*fixed, *flags])
        command.__annotations__ = {
            **{key: value for key, value in command.__annotations__.items() if key != "features"},
            **{name: bool for name in by_parameter}}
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
        chosen_words = [feature.word for name, feature in by_parameter.items()
                        if features.get(name)]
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
            kinds = catalog.select([choice.value for choice in type or ()],
                                   [choice.value for choice in sanitize or ()], chosen_words)
            compilers = _compilers_selected(
                toolchains, target, toolchain.value if toolchain else None, narrowed)
            trees = tree_folders(target.root, kinds, compilers, present)
            if with_all is not None and not narrowed and not toolchain:
                trees += [folder for folder in with_all(target)
                          if present(folder) and folder not in trees]
        raise typer.Exit(clean_trees(target, trees, yes=yes))
