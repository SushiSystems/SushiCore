# commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the `map` command group a Sushi command line mounts."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from ..app_window import AppWindow, Window
from ..command_groups import K_MAP
from .dependency_analysis import DependencyAnalysis, Relation
from .errors import MapError
from .map_builder import MapBuilder
from .map_page import MapPage
from .model import RepositoryMap
from .repository_files import DiskRepositoryFiles, RepositoryFiles

if TYPE_CHECKING:
    import typer


K_PAGE_PATH = Path("build") / "map" / "index.html"
K_SHOWN = 20


def create_map_app(
    *,
    program: str,
    project_root: Callable[[], Path],
    report: Callable[[str], None] = print,
    group_cls: type | None = None,
    window: Window | None = None,
    files: Callable[[Path], RepositoryFiles] = DiskRepositoryFiles,
    invocation: str | None = None,
) -> "typer.Typer":
    """Returns the `map` application: the window by default, and one subcommand per question.

    Args:
        program: The name of the command line, used in the examples of the help.
        project_root: Returns the repository root; called when a command runs.
        report: Prints one line of the result the way the CLI prints.
        group_cls: The click group class the CLI draws its help with, or None for typer's own.
        window: What shows the page; a browser app window by default.
        files: Returns what reads the repository at a root; the working tree on disk by default.
        invocation: The command line an example starts with; `<program> map` when None.
    """
    import typer

    say = invocation or f"{program} map"
    shown = window or AppWindow()
    options = {} if group_cls is None else {"cls": group_cls}
    app = typer.Typer(
        help=f"Show who depends on whom. `{say}` alone opens the dependency graph in a window.",
        invoke_without_command=True,
        add_completion=False,
        **options,
    )

    def read() -> RepositoryMap:
        """Returns the dependency map of the repository the command runs in."""
        root = project_root()
        return MapBuilder(files(root), root.name).build()

    def fail(error: MapError) -> "typer.Exit":
        """Prints *error* and returns the exit that ends the command with status 1."""
        report(str(error))
        return typer.Exit(1)

    def describe(relation: Relation, other: str, repository: RepositoryMap) -> str:
        """Returns one line about *relation*, naming the module at *other*."""
        parts = [f"{relation.includes} includes"] if relation.includes else ["no includes"]
        if relation.link is None:
            parts.append("not declared")
        else:
            parts.append("public" if relation.link.public else "private")
        where = relation.first_include or (relation.link.where if relation.link else "")
        return f"  {repository.modules[other].name:<32} {', '.join(parts):<28} {where}"

    def open_map(
        context,
        out: Path | None = typer.Option(None, help="Write the page here instead of build/map/."),
        no_open: bool = typer.Option(False, "--no-open", help="Write the page and open nothing."),
    ) -> None:
        """Opens the dependency graph of the repository in a window."""
        if context.invoked_subcommand is not None:
            return
        page = out or project_root() / K_PAGE_PATH
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(MapPage(read()).render(), encoding="utf-8")
        report(f"map: {page}")
        if not no_open:
            shown.open(page)

    # typer resolves annotations against module globals, where this module keeps typer unimported.
    open_map.__annotations__["context"] = typer.Context
    app.callback()(open_map)

    @app.command(help="List who depends on a module.", epilog=f"{say} who core")
    def who(module: str = typer.Argument(..., help="A module name or its folder.")) -> None:
        """Lists the modules that depend on *module*, the heaviest user first."""
        repository = read()
        analysis = DependencyAnalysis(repository)
        try:
            found = analysis.find(module)
        except MapError as error:
            raise fail(error) from error
        relations = analysis.dependents(found.directory)
        report(f"{len(relations)} modules depend on {found.name}  ({found.directory})")
        for relation in relations:
            report(describe(relation, relation.source, repository))

    @app.command(help="List what a module depends on.", epilog=f"{say} deps core")
    def deps(module: str = typer.Argument(..., help="A module name or its folder.")) -> None:
        """Lists the modules *module* depends on, the most included first."""
        repository = read()
        analysis = DependencyAnalysis(repository)
        try:
            found = analysis.find(module)
        except MapError as error:
            raise fail(error) from error
        relations = analysis.dependencies(found.directory)
        report(f"{found.name} depends on {len(relations)} modules  ({found.directory})")
        for relation in relations:
            report(describe(relation, relation.target, repository))

    @app.command(help="Show the chain that makes one module need another.", epilog=f"{say} why editor core")
    def why(
        module: str = typer.Argument(..., help="The module that depends."),
        needs: str = typer.Argument(..., help="The module it ends up needing."),
    ) -> None:
        """Prints a shortest chain of dependencies from *module* to *needs*, with the lines that make it."""
        repository = read()
        analysis = DependencyAnalysis(repository)
        try:
            start, goal = analysis.find(module), analysis.find(needs)
        except MapError as error:
            raise fail(error) from error
        chain = analysis.path(start.directory, goal.directory)
        if not chain:
            report(f"{start.name} does not depend on {goal.name}")
            return
        report(f"{start.name} needs {goal.name} through {len(chain)} step{'s' if len(chain) > 1 else ''}")
        for relation in chain:
            names = f"{repository.modules[relation.source].name} -> {repository.modules[relation.target].name}"
            where = relation.first_include or (relation.link.where if relation.link else "")
            report(f"  {names:<48} {where}")

    @app.command(help="Show what stands in the way of unplugging modules.", epilog=f"{say} detach physics water")
    def detach(modules: list[str] = typer.Argument(..., help="The modules that would leave together.")) -> None:
        """Lists every module outside *modules* that still depends on one of them."""
        repository = read()
        analysis = DependencyAnalysis(repository)
        try:
            leaving = {analysis.find(name).directory for name in modules}
        except MapError as error:
            raise fail(error) from error
        relations = analysis.detachment(leaving)
        names = ", ".join(sorted(repository.modules[d].name for d in leaving))
        if not relations:
            report(f"nothing outside depends on {names}; it comes out clean")
            return
        holders = {relation.source for relation in relations}
        files = set().union(*(analysis.files_between(relation) for relation in relations))
        includes = sum(relation.includes for relation in relations)
        links = sum(1 for relation in relations if relation.link is not None and relation.link.direct)
        report(f"to unplug {names}: {len(holders)} modules still need it, "
               f"through {includes} includes in {len(files)} files and {links} CMake dependencies")
        for relation in relations:
            report(describe(relation, relation.source, repository) + f"  -> {repository.modules[relation.target].name}")

    @app.command(help="List cycles, undeclared and unused dependencies.", epilog=f"{say} problems --all")
    def problems(
        every: bool = typer.Option(False, "--all", help="Print every finding."),
        check: bool = typer.Option(False, "--check", help="Exit with status 1 when there is a finding."),
    ) -> None:
        """Lists where the module graph is in trouble."""
        repository = read()
        analysis = DependencyAnalysis(repository)
        name = lambda directory: repository.modules[directory].name
        cycles = [" <-> ".join(name(d) for d in group) for group in analysis.cycles()]
        undeclared = [f"{name(r.source)} -> {name(r.target)}  {r.first_include}" for r in analysis.undeclared()]
        unused = [f"{name(r.source)} -> {name(r.target)}  {r.link.where}" for r in analysis.unused() if r.link]
        sections = (
            ("modules that include each other in a circle", cycles),
            ("included, but no CMake line declares it", undeclared),
            ("declared in CMake, but nothing includes it", unused),
        )
        for title, lines in sections:
            report(f"{title}: {len(lines)}")
            visible = lines if every else lines[:K_SHOWN]
            for line in visible:
                report(f"  {line}")
            if len(visible) < len(lines):
                report(f"  ... {len(lines) - len(visible)} more; --all prints them")
        if check and any(lines for _, lines in sections):
            raise typer.Exit(1)

    return app


def register_map_command(
    app: "typer.Typer",
    *,
    program: str,
    panel: str,
    project_root: Callable[[], Path],
    report: Callable[[str], None] = print,
    group_cls: type | None = None,
) -> None:
    """Adds the `map` group to *app* under *panel*; the arguments are those of `create_map_app`."""
    group = create_map_app(program=program, project_root=project_root, report=report, group_cls=group_cls)
    app.add_typer(group, name=K_MAP, rich_help_panel=panel)
