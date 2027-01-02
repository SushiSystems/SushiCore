# renderer.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the Renderer protocol and its Rich, plain and JSON backends.

The reasoning is in the overview document in the version history, section `renderer`.
"""

from __future__ import annotations

import io
import logging
import sys
from typing import TYPE_CHECKING, Callable, Iterable, Literal, Protocol, TextIO, final

from .events import event_line
from .plain_text import plain_text
from .theme import Theme

if TYPE_CHECKING:
    from rich.console import Console as RichConsole

_log = logging.getLogger(__name__)


class Renderer(Protocol):
    """The interface Console needs and nothing more."""

    def line(self, level: str, style: str, prefix: str, message: str) -> None:
        """Draw one prefixed message of the given level: info, success, warn or error."""
        ...

    def command(self, cmd_style: str, prefix_style: str, prefix: str, cmd: str) -> None:
        """Echo a command about to run."""
        ...

    def header(self, title: str, style: str) -> None:
        """Draw a section header."""
        ...

    def panel(self, title: str, body: str, border_style: str) -> None:
        """Draw a bordered block of text under a title."""
        ...

    def table(
        self,
        title: str,
        columns: list[str],
        rows: list[list[str]],
        header_style: str,
        group_by: str | None = None,
    ) -> None:
        """Draw a table of string cells under a title, grouped by one column when named."""
        ...

    def progress(self, label: str, index: int, count: int, fraction: float | None) -> None:
        """Report step ``index`` of ``count`` for ``label``, with a fraction when known."""
        ...

    def result(self, ok: bool, payload: dict) -> None:
        """Report the command's outcome and its structured payload."""
        ...

    def prompt(self, prompt_id: str, message: str, default: str | None) -> str:
        """Ask a question and return the answer, or ``default or ""`` on an empty answer or EOF."""
        ...

    @property
    def raw(self) -> RichConsole:
        """Return the underlying Rich ``Console`` for callers that render Rich objects directly."""
        ...


def force_utf8(streams: Iterable[object], log: logging.Logger | None = None) -> None:
    """Reconfigure each stream to UTF-8 so Rich glyphs never raise on a legacy console.

    Args:
        streams: The streams to switch; one without a ``reconfigure`` method is left alone.
        log: Where a refusal is recorded as a warning; this module's logger when None.
    """
    sink = _log if log is None else log
    for stream in streams:
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError) as error:
                sink.warning(
                    "a standard stream was not switched to UTF-8 (%s: %s); it keeps its encoding",
                    type(error).__name__,
                    error,
                )


def _force_utf8_streams() -> None:
    """Reconfigure stdout and stderr to UTF-8 so Rich glyphs never raise on a legacy console."""
    force_utf8((sys.stdout, sys.stderr))


def _answer(raw: str | None, default: str | None) -> str:
    """Return the stripped answer, or ``default or ""`` when the answer is empty or missing."""
    text = (raw or "").strip()
    return text if text else (default or "")


def _progress_text(label: str, index: int, count: int, fraction: float | None) -> str:
    """Format a progress step as ``[label] index/count`` plus a percentage when known."""
    text = f"[{label}] {index}/{count}"
    if fraction is not None:
        text += f" ({fraction * 100:.0f}%)"
    return text


@final
class RichRenderer:
    """Render through Rich; ``no_color=True`` keeps the layout and strips the ANSI codes."""

    def __init__(
        self,
        theme: Theme,
        no_color: bool = False,
        stream: TextIO | None = None,
        enable_virtual_terminal: Callable[[], bool] | None = None,
    ) -> None:
        """Build the Rich console with the theme's styles registered.

        Args:
            theme: The theme whose styles the console registers.
            no_color: Whether the console strips colour.
            stream: Where the console writes; stdout, switched to UTF-8, when None.
            enable_virtual_terminal: The call that switches virtual terminal processing on, run
                once; the Win32 switch of ``sushicore.windows_console`` when None.
        """
        from rich.console import Console as _RichConsole
        from rich.theme import Theme as _RichTheme

        if enable_virtual_terminal is None:
            from .windows_console import enable_virtual_terminal

        if stream is None:
            _force_utf8_streams()
        enable_virtual_terminal()
        self._theme = theme
        self._console = _RichConsole(
            theme=_RichTheme(theme.as_rich_styles()), no_color=no_color, file=stream,
        )

    @property
    def raw(self) -> RichConsole:
        """Return the Rich console this renderer prints through."""
        return self._console

    def line(self, level: str, style: str, prefix: str, message: str) -> None:
        """Print the message behind a styled prefix; the level only matters to machine readers."""
        lead = f"[{style}]{prefix}[/{style}] " if prefix else ""
        self._console.print(f"{lead}{message}")

    def command(self, cmd_style: str, prefix_style: str, prefix: str, cmd: str) -> None:
        """Print ``Executing:`` and the styled command."""
        lead = f"[{prefix_style}]{prefix}[/{prefix_style}] " if prefix else ""
        self._console.print(f"{lead}Executing: [{cmd_style}]{cmd}[/{cmd_style}]")

    def header(self, title: str, style: str) -> None:
        """Print a blank line and a rule holding the title."""
        from .ui.header import Header

        self._console.print(Header(title).render(self._theme))

    def panel(self, title: str, body: str, border_style: str) -> None:
        """Print the body inside a bordered panel under the title."""
        from .ui.panel import Panel

        self._console.print(Panel(title, body).render(self._theme))

    def table(
        self,
        title: str,
        columns: list[str],
        rows: list[list[str]],
        header_style: str,
        group_by: str | None = None,
    ) -> None:
        """Print the rows as a table under one header rule, grouped when a column is named."""
        from .ui.table import Table

        table = Table(tuple(columns), tuple(tuple(row) for row in rows), title, group_by)
        self._console.print(table.render(self._theme))

    def progress(self, label: str, index: int, count: int, fraction: float | None) -> None:
        """Print ``[label] index/count`` and a percentage when the fraction is known."""
        self._console.print(_progress_text(label, index, count, fraction), markup=False)

    def result(self, ok: bool, payload: dict) -> None:
        """Print nothing; the lines already told the reader the outcome."""

    def prompt(self, prompt_id: str, message: str, default: str | None) -> str:
        """Ask through ``rich.prompt.Prompt`` and return the answer."""
        from rich.prompt import Prompt

        try:
            answer = Prompt.ask(message, default=default, console=self._console)
        except EOFError:
            answer = None
        return _answer(answer, default)


class PlainRenderer:
    """Render as plain text with no markup interpretation."""

    def __init__(self, stream: TextIO | None = None, input_stream: TextIO | None = None) -> None:
        """Write to ``stream``, or to stdout; read answers from ``input_stream``, or through ``input()``."""
        self._stream = stream or sys.stdout
        self._input_stream = input_stream

    @property
    def raw(self) -> RichConsole:
        """Return a colourless Rich console bound to this renderer's stream."""
        from rich.console import Console as _RichConsole

        return _RichConsole(no_color=True, file=self._stream)

    def _write(self, text: str) -> None:
        """Print one line to the stream."""
        print(text, file=self._stream)

    def line(self, level: str, style: str, prefix: str, message: str) -> None:
        """Print the prefix and the message separated by one space."""
        self._write(f"{prefix} {message}" if prefix else message)

    def command(self, cmd_style: str, prefix_style: str, prefix: str, cmd: str) -> None:
        """Print ``Executing:`` and the command."""
        lead = f"{prefix} " if prefix else ""
        self._write(f"{lead}Executing: {cmd}")

    def header(self, title: str, style: str) -> None:
        """Print the title between two rules of dashes."""
        self._write("")
        rule = "-" * max(len(title), 3)
        self._write(f"{rule}\n{title}\n{rule}")

    def panel(self, title: str, body: str, border_style: str) -> None:
        """Print the body between a titled rule and a closing rule."""
        self._write(f"--- {title} ---")
        self._write(body)
        self._write("-" * (len(title) + 8))

    def table(
        self,
        title: str,
        columns: list[str],
        rows: list[list[str]],
        header_style: str,
        group_by: str | None = None,
    ) -> None:
        """Print the title, a header row and the rows, cells joined by two spaces."""
        if title:
            self._write(title)
        self._write("  ".join(columns))
        for row in rows:
            self._write("  ".join(row))

    def progress(self, label: str, index: int, count: int, fraction: float | None) -> None:
        """Print ``[label] index/count`` and a percentage when the fraction is known."""
        self._write(_progress_text(label, index, count, fraction))

    def result(self, ok: bool, payload: dict) -> None:
        """Print nothing; the lines already told the reader the outcome."""

    def prompt(self, prompt_id: str, message: str, default: str | None) -> str:
        """Ask on the stream and read one line from the input stream, or ask through ``input()``."""
        suffix = f" [{default}]" if default else ""
        question = f"{message}{suffix}: "
        if self._input_stream is not None:
            self._stream.write(question)
            self._stream.flush()
            return _answer(self._input_stream.readline(), default)
        try:
            answer = input(question)
        except EOFError:
            answer = None
        return _answer(answer, default)


@final
class TerminalMemoryRenderer(PlainRenderer):
    """Render as plain text, with a raw Rich console that is a terminal of a given colour system.

    The terminal is in memory: nothing reaches the real console. A test reads what a coloured
    terminal of a given width would have shown from the stream.
    """

    def __init__(
        self, color_system: Literal["standard", "256", "truecolor", "windows"], width: int = 80,
        no_color: bool = False, stream: io.StringIO | None = None,
        input_stream: TextIO | None = None,
    ) -> None:
        """Write to ``stream``, or to a new in-memory text stream.

        Args:
            color_system: The Rich colour system of the terminal, such as ``"standard"``,
                ``"256"`` or ``"truecolor"``.
            width: The terminal's width in columns.
            no_color: Whether the terminal strips colour.
            stream: Where the terminal writes; a new ``io.StringIO`` when None.
            input_stream: Where answers are read from, as for :class:`PlainRenderer`.
        """
        from rich.console import Console as _RichConsole

        self._memory = stream if stream is not None else io.StringIO()
        super().__init__(stream=self._memory, input_stream=input_stream)
        self._terminal = _RichConsole(
            file=self._stream, force_terminal=True, color_system=color_system,
            no_color=no_color, width=width,
        )

    @property
    def raw(self) -> RichConsole:
        """Return the in-memory terminal, the same Rich console on every call."""
        return self._terminal

    def written(self) -> str:
        """Return everything written to the stream so far."""
        return self._memory.getvalue()


@final
class JSONRenderer:
    """Write one JSON event per line to stdout and route every stray Rich print to stderr."""

    def __init__(self, stream: TextIO | None = None, error_stream: TextIO | None = None,
                 input_stream: TextIO | None = None) -> None:
        """Bind the event stream, the error stream and the stream prompts read from."""
        if stream is None:
            _force_utf8_streams()
        self._stream = stream or sys.stdout
        self._error_stream = error_stream or sys.stderr
        self._input_stream = input_stream or sys.stdin

    @property
    def raw(self) -> RichConsole:
        """Return a colourless Rich console bound to the error stream."""
        from rich.console import Console as _RichConsole

        return _RichConsole(no_color=True, file=self._error_stream)

    def _emit(self, kind: str, **fields: object) -> None:
        """Write one event line and flush."""
        self._stream.write(event_line(kind, **fields) + "\n")
        self._stream.flush()

    def line(self, level: str, style: str, prefix: str, message: str) -> None:
        """Emit a ``line`` event carrying the level the caller passed."""
        self._emit("line", level=level, message=message)

    def command(self, cmd_style: str, prefix_style: str, prefix: str, cmd: str) -> None:
        """Emit a ``command`` event."""
        self._emit("command", command=cmd)

    def header(self, title: str, style: str) -> None:
        """Emit a ``header`` event."""
        self._emit("header", title=title)

    def panel(self, title: str, body: str, border_style: str) -> None:
        """Emit a ``panel`` event."""
        self._emit("panel", title=title, body=body)

    def table(
        self,
        title: str,
        columns: list[str],
        rows: list[list[str]],
        header_style: str,
        group_by: str | None = None,
    ) -> None:
        """Emit a ``table`` event of plain text, with no grouping because the reader is a program."""
        self._emit("table", title=plain_text(title), columns=[plain_text(column) for column in columns],
                   rows=[[plain_text(cell) for cell in row] for row in rows])

    def progress(self, label: str, index: int, count: int, fraction: float | None) -> None:
        """Emit a ``progress`` event."""
        self._emit("progress", label=label, index=index, count=count, fraction=fraction)

    def result(self, ok: bool, payload: dict) -> None:
        """Emit a ``result`` event."""
        self._emit("result", ok=ok, payload=payload)

    def prompt(self, prompt_id: str, message: str, default: str | None) -> str:
        """Emit a ``prompt`` event, read one line from the input stream and return the answer."""
        self._emit("prompt", id=prompt_id, message=message, default=default)
        return _answer(self._input_stream.readline(), default)
