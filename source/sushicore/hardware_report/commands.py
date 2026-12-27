# commands.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the `report` command group a Sushi command line mounts."""

from __future__ import annotations

import platform
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from ..errors import SushiCoreError
from ..app_window import AppWindow, Window
from .analyse.csv_export import csv_tables
from .analyse.diagnosis import diagnose
from .analyse.fleet import fleet_of
from .analyse.report_page import ReportPage
from .analyse.terminal_summary import K_SHOWN, summary_lines
from .collect.collector import CollectOptions
from .collect.run_limits import K_DEFAULT_SILENCE, K_DEFAULT_TIMEOUT, RunLimits
from .collect.session import collect_to_file
from .errors import HardwareReportError, ReportFormatError
from .kit.kit_builder import KitBuilder
from .record.model import HardwareReport
from .record.report_file import K_REPORT_SUFFIX, read_report
from .suite_source import SuiteSource

if TYPE_CHECKING:
    import typer

K_REPORT = "report"
K_PAGE_NAME = "hardware_report.html"
K_STOPPED = 130


def read_reports(paths: Sequence[Path]) -> list[HardwareReport]:
    """Returns the report of each file; a folder stands for every report file in it.

    Raises:
        HardwareReportError: A path does not exist, or no report is among them.
        ReportFormatError: A file is not a report; the message names it.
    """
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.glob(f"*{K_REPORT_SUFFIX}")))
        elif path.is_file():
            files.append(path)
        else:
            raise HardwareReportError(f"there is no file or folder {path}")
    if not files:
        raise HardwareReportError(f"no *{K_REPORT_SUFFIX} file was found")
    reports = []
    for file in files:
        try:
            reports.append(read_report(file.read_text(encoding="utf-8-sig")))
        except (ReportFormatError, UnicodeDecodeError) as error:
            raise ReportFormatError(f"{file}: {error}") from error
    return reports


def create_report_app(*, invocation: str, source: SuiteSource | None = None,
                      report: Callable[[str], None] = print, group_cls: type | None = None,
                      window: Window | None = None) -> "typer.Typer":
    """Returns the `report` application.

    Args:
        invocation: The command line an example starts with, such as `sb report`.
        source: The project's benchmarks; without one the group only reads report files.
        report: Prints one line of the result the way the CLI prints.
        group_cls: The click group class the CLI draws its help with, or None for typer's own.
        window: What shows the page; a browser app window by default.
    """
    import typer

    options = {} if group_cls is None else {"cls": group_cls}
    measure = "" if source is None else f"{invocation} collect\n"
    app = typer.Typer(help="Measure a machine's devices, and read the reports of many machines.",
                      epilog=f"{measure}{invocation} show friend.hwreport.json\n{invocation} page reports/",
                      no_args_is_help=True, add_completion=False, **options)
    folder = source.folder if source is not None else Path.cwd
    paths_help = "Report files, or folders of them. Defaults to the folder `collect` writes to."

    def fail(error: Exception) -> "typer.Exit":
        """Prints *error* and returns the exit that ends the command with status 1."""
        report(str(error))
        return typer.Exit(1)

    if source is not None:
        _add_suite_commands(app, invocation, source, report, fail)

    @app.command(help="Say what the reports hold and where the trouble is.",
                 epilog=f"{invocation} show friend.hwreport.json")
    def show(paths: list[Path] = typer.Argument(None, help=paths_help),
             every: bool = typer.Option(False, "--all", help="Print every finding.")) -> None:
        """Prints the devices, their ceilings and the findings."""
        try:
            fleet = fleet_of(read_reports(paths or [folder()]))
        except (SushiCoreError, OSError) as error:
            raise fail(error) from error
        for line in summary_lines(fleet, diagnose(fleet), None if every else K_SHOWN):
            report(line)

    @app.command(help="Draw the reports side by side as one HTML page.",
                 epilog=f"{invocation} page reports/")
    def page(paths: list[Path] = typer.Argument(None, help=paths_help),
             out: Path | None = typer.Option(None, help="Write the page here."),
             no_open: bool = typer.Option(False, "--no-open", help="Write it and open nothing."),
             ) -> None:
        """Writes the page and opens it."""
        try:
            fleet = fleet_of(read_reports(paths or [folder()]))
            target = out or folder() / K_PAGE_NAME
            target.parent.mkdir(parents=True, exist_ok=True)
            text = ReportPage(fleet, diagnose(fleet), "Hardware report").render()
            target.write_text(text, encoding="utf-8", newline="\n")
        except (SushiCoreError, OSError) as error:
            raise fail(error) from error
        report(f"page: {target}")
        if not no_open:
            (window or AppWindow()).open(target)

    @app.command(help="Write the reports as CSV tables.",
                 epilog=f"{invocation} export reports/ --out build/tables")
    def export(paths: list[Path] = typer.Argument(None, help=paths_help),
               out: Path | None = typer.Option(None, help="The folder the tables go to."),
               ) -> None:
        """Writes one file per table: measurements, characteristics, devices and findings."""
        try:
            fleet = fleet_of(read_reports(paths or [folder()]))
            target = out or folder() / "tables"
            target.mkdir(parents=True, exist_ok=True)
            for name, text in csv_tables(fleet, diagnose(fleet)).items():
                (target / name).write_text(text, encoding="utf-8", newline="")
                report(f"table: {target / name}")
        except (SushiCoreError, OSError) as error:
            raise fail(error) from error

    return app


def register_report_command(app: "typer.Typer", *, program: str, panel: str, source: SuiteSource,
                            report: Callable[[str], None] = print,
                            group_cls: type | None = None) -> None:
    """Adds the `report` group to *app* under *panel*; the rest is that of `create_report_app`."""
    group = create_report_app(invocation=f"{program} {K_REPORT}", source=source, report=report,
                              group_cls=group_cls)
    app.add_typer(group, name=K_REPORT, rich_help_panel=panel)


def _add_suite_commands(app: "typer.Typer", invocation: str, source: SuiteSource,
                        report: Callable[[str], None],
                        fail: Callable[[Exception], "typer.Exit"]) -> None:
    """Adds the two commands that need built benchmarks: `collect` and `kit`."""
    import typer

    tree_help = "The build tree the benchmarks are in. Defaults to the Release tree."

    @app.command(help="Run the benchmarks on every device and write one report file.",
                 epilog=f"{invocation} collect --only gemm --device 0")
    def collect(
        label: str = typer.Option("", help="A name for this machine, written in the report."),
        only: list[str] = typer.Option([], help="Run this program alone; repeat it for more."),
        device: list[int] = typer.Option([], help="Measure this device alone; repeat for more."),
        timeout: float = typer.Option(K_DEFAULT_TIMEOUT, help="Seconds one program may run."),
        silence: float = typer.Option(K_DEFAULT_SILENCE,
                                      help="Seconds one may run without a new result."),
        out: Path | None = typer.Option(None, help="The folder the file goes to."),
        tree: str | None = typer.Option(None, "--build-dir", help=tree_help),
    ) -> None:
        """Runs the suite on this machine."""
        try:
            path = collect_to_file(source.suite(tree), out or source.folder(),
                                   CollectOptions(label, tuple(only), tuple(device),
                                                  RunLimits(timeout, silence)), report)
        except (SushiCoreError, OSError) as error:
            raise fail(error) from error
        except KeyboardInterrupt:
            report("stopped; the report file holds every program that had finished")
            raise typer.Exit(K_STOPPED) from None
        report(f"report: {path}")

    @app.command(help="Pack the benchmarks for a machine without a checkout.",
                 epilog=f"{invocation} kit")
    def kit(
        out: Path | None = typer.Option(None, help="The zip file to write."),
        tree: str | None = typer.Option(None, "--build-dir", help=tree_help),
    ) -> None:
        """Writes a zip a person unpacks and runs with `python collect.py`."""
        try:
            suite = source.suite(tree)
            name = f"{suite.identity.project}-{suite.identity.version}-bench-" \
                   f"{platform.system()}-{platform.machine()}.zip".lower()
            builder = KitBuilder(suite, source.plugins(), source.notices())
            path = builder.build(out or source.folder() / name, report)
        except (SushiCoreError, OSError) as error:
            raise fail(error) from error
        report(f"kit: {path} ({path.stat().st_size / 1e6:.0f} MB)")
