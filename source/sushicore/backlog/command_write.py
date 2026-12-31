# command_write.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The `backlog` commands that change the store: add, set, close, pin, move, the areas, renumber and migrate."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from .command_context import CommandContext, json_option, shown_path
from .migrate import BacklogMigrator
from .model import K_URGENT_REASONS
from .renumber import BacklogRenumberer

if TYPE_CHECKING:
    import typer


def _because_option() -> str:
    """Returns the option that names what makes an entry P0 or P1."""
    import typer

    return typer.Option("", "--because", help=f"Why it is P0 or P1: {', '.join(K_URGENT_REASONS)}.")


def _approved_option() -> str:
    """Returns the option that carries the owner's permission for a P2 or P3 entry."""
    import typer

    return typer.Option("", "--approved", help="The owner's own words, when they allowed a P2 or P3 entry.")


def _priority_option() -> str:
    """Returns the option that states an entry's priority; it has no default."""
    import typer

    return typer.Option(..., "--priority", help="P0, P1, P2 or P3; P2 and P3 are the owner's to allow.")


def register_add_work(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `add work`: an entry of work to build, fix or check, printing the ID it took."""
    import typer

    @group.command(
        "work",
        epilog=f"{context.invocation} add work --area PHYSICS --priority P1 --because blocks-work "
               "--title \"Fix the step\" --done-when \"the test passes\"",
    )
    def add_work(
        area: str = typer.Option(..., "--area", help="The area."),
        priority: str = _priority_option(),
        because: str = _because_option(),
        title: str = typer.Option(..., "--title", help="An imperative sentence, at most 90 characters."),
        done_when: str = typer.Option(..., "--done-when", help="One acceptance criterion, at most 160 characters."),
        source: str = typer.Option("", "--source", help="A path from the root, with an optional §<n>."),
        approved: str = _approved_option(),
        blocked_by: str = typer.Option("", "--blocked-by", help="IDs, or 'external: <reason>'; makes the entry blocked."),
        decision: bool = typer.Option(False, "--decision", help="The entry waits for the owner's ruling."),
        as_json: bool = json_option(),
    ) -> None:
        """Add an entry of work and print its ID."""
        entry = context.editor().add_work(
            area=area, priority=priority, title=title, done_when=done_when, source=source,
            blocked_by=blocked_by, state="decision" if decision else None, because=because, approved=approved,
        )
        context.emit({"id": entry.ident}, [entry.ident], as_json)


def register_add_issue(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `add issue`: an entry for a condition a reader meets, printing the ID it took."""
    import typer

    @group.command(
        "issue",
        epilog=f"{context.invocation} add issue --area BUILD --priority P1 --because broken-gate "
               "--title \"The link fails\" --done-when \"the linker fix is taken\" "
               "--symptom \"link.exe exits 1120\" --workaround none",
    )
    def add_issue(
        area: str = typer.Option(..., "--area", help="The area."),
        title: str = typer.Option(..., "--title", help="The condition as a reader meets it, at most 90 characters."),
        done_when: str = typer.Option(..., "--done-when", help="One acceptance criterion, at most 160 characters."),
        symptom: str = typer.Option(..., "--symptom", help="What a reader sees; written to the detail file."),
        workaround: str = typer.Option(
            ..., "--workaround", help="What a reader does, or 'none'; written to the detail file."),
        origin: str = typer.Option("own", "--origin", help="own, toolchain, dependency or '<repository> B-<n>'."),
        priority: str = _priority_option(),
        because: str = _because_option(),
        source: str = typer.Option("", "--source", help="A path from the root, with an optional §<n>."),
        approved: str = _approved_option(),
        blocked_by: str = typer.Option(
            "", "--blocked-by", help="IDs, or 'external: <reason>'; an origin not own blocks on itself by default."),
        as_json: bool = json_option(),
    ) -> None:
        """Add an entry for a condition a reader meets and print its ID."""
        entry = context.editor().add_issue(
            area=area, title=title, done_when=done_when, symptom=symptom, workaround=workaround,
            origin=origin, priority=priority, source=source, blocked_by=blocked_by, because=because,
            approved=approved,
        )
        context.emit({"id": entry.ident}, [entry.ident], as_json)


def register_set(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `set`: one column of an entry."""
    import typer

    @group.command(
        "set", epilog=f"{context.invocation} set B-12 Pri P0 --because data-loss\n"
                      f"{context.invocation} set B-12 Pri P3 --approved \"lower it\"\n"
                      f"{context.invocation} set B-12 State open",
    )
    def set_command(
        ident: str = typer.Argument(..., help="The ID."),
        column: str = typer.Argument(..., help="The column, as the table heads it."),
        value: str = typer.Argument(..., help="The new value; an empty string clears it."),
        because: str = _because_option(),
        approved: str = _approved_option(),
    ) -> None:
        """Change one column of an entry."""
        entry = context.editor().set_value(ident, column, value, because=because, approved=approved)
        context.report(" | ".join(entry.cells()))


def register_close(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `close`: deletes an entry and prints the changelog line to write."""
    import typer

    @group.command(
        "close",
        epilog=f"{context.invocation} close B-12\n{context.invocation} close B-12 --commit 1a2b3c4",
    )
    def close(
        ident: str = typer.Argument(..., help="The ID."),
        commit: Optional[str] = typer.Option(
            None, "--commit",
            help="The commit that did the work, when it exists; leave it out to close in that commit.",
        ),
        as_json: bool = json_option(),
    ) -> None:
        """Delete an entry and print the changelog line to write."""
        closed = context.editor().close(ident, commit=commit)
        context.emit(
            {"id": closed.entry.ident, "changelog": closed.changelog_line}, [closed.changelog_line], as_json)


def register_pin(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `pin`: an entry in the owner's pins."""
    import typer

    @group.command("pin", epilog=f"{context.invocation} pin B-12 --at 1")
    def pin(
        ident: str = typer.Argument(..., help="The entry."),
        at: Optional[int] = typer.Option(None, "--at", help="Its place in the pins, from 1; last by default."),
    ) -> None:
        """Put an entry in the owner's pins, which `next` returns first."""
        context.report(", ".join(context.editor().pin(ident, at)))


def register_unpin(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `unpin`: an entry out of the pins."""
    import typer

    @group.command("unpin", epilog=f"{context.invocation} unpin B-12")
    def unpin(ident: str = typer.Argument(..., help="The pinned entry.")) -> None:
        """Take an entry out of the pins."""
        context.report(", ".join(context.editor().unpin(ident)) or "no pins")


def register_move(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `move`: an entry to another area."""
    import typer

    @group.command("move", epilog=f"{context.invocation} move B-12 RENDERING")
    def move(
        ident: str = typer.Argument(..., help="The ID."),
        area: str = typer.Argument(..., help="The area it moves to."),
    ) -> None:
        """Move an entry to another area."""
        left = context.editor().move(ident, area)
        context.report(f"{ident}: {left} -> {area}")


def register_area_list(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `area list`: the areas of the backlog."""

    @group.command("list", epilog=f"{context.invocation} area list")
    def area_list(as_json: bool = json_option()) -> None:
        """List the areas."""
        areas = list(context.store().config().areas)
        context.emit(areas, areas, as_json)


def register_area_add(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `area add`: an area and its empty file."""
    import typer

    @group.command("add", epilog=f"{context.invocation} area add RENDERING")
    def area_add(name: str = typer.Argument(..., help="The area, upper case words joined by _.")) -> None:
        """Add an area and its empty file."""
        context.report(", ".join(context.editor().add_area(name)))


def register_area_merge(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `area merge`: the entries of one area into another, and the emptied area deleted."""
    import typer

    @group.command("merge", epilog=f"{context.invocation} area merge MATTER MATTER_PRECISION")
    def area_merge(
        into: str = typer.Argument(..., help="The area that stays."),
        source: str = typer.Argument(..., help="The area whose entries move and which is deleted."),
    ) -> None:
        """Move every entry of one area into another and delete the emptied one."""
        count = context.editor().merge_areas(into, source)
        context.report(f"{count} entries: {source} -> {into}")


def register_renumber(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `renumber`: the merge of two branches of the backlog."""
    import typer

    @group.command("renumber", epilog=f"{context.invocation} renumber --target main")
    def renumber(
        target: str = typer.Option("main", "--target", help="The branch whose entries keep their IDs."),
    ) -> None:
        """Give each entry that shares an ID with another the next free number."""
        result = BacklogRenumberer(context.store(), target).run()
        lines = [f"{old} -> {new}" for old, new in result.renames]
        for line in lines or ["no ID is shared"]:
            context.report(line)
        context.report("ids.toml and README.md are rewritten from both sides of any conflict")


def register_migrate(group: "typer.Typer", context: CommandContext) -> None:
    """Adds `migrate`: a store of RW and KI tables moved to one table of B-<n>, with its ID map."""

    @group.command("migrate", epilog=f"{context.invocation} migrate")
    def migrate() -> None:
        """Move every RW and KI entry to its B-<n> and write docs/backlog/ID_MAP.md."""
        result = BacklogMigrator(context.store()).run()
        for old, new in result.renames:
            context.report(f"{old} -> {new}")
        context.report(f"{len(result.renames)} entries moved; docs/backlog/ID_MAP.md names each old ID")
