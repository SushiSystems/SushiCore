# collector.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs a suite on each device of the machine and puts the results together as one report."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import final

from ..errors import ReportFormatError, SuiteError
from ..record.model import (
    Characteristic, Device, DeviceReport, Fact, HardwareReport, ProgramEnd, ProgramRun,
)
from ..record.result_stream import K_STREAM_VARIABLE, ResultStream, ResultStreamReader
from .exit_codes import exit_meaning, program_end
from .machine_probe import MachineProbe
from .program_launcher import ProgramExit, ProgramLauncher
from .redactor import Redactor
from .run_limits import RunLimits
from .suite import BenchSuite

K_STREAM_FILE = "results.jsonl"


@final
@dataclass(frozen=True, slots=True)
class CollectOptions:
    """Holds what a collection leaves out; an empty selection keeps everything."""

    label: str = ""
    programs: tuple[str, ...] = ()
    devices: tuple[int, ...] = ()
    limits: RunLimits = RunLimits()


@final
class Collector:
    """Runs every program in a process of its own, so that one crash costs one program."""

    def __init__(self, suite: BenchSuite, *, launcher: ProgramLauncher, probe: MachineProbe,
                 redactor: Redactor, folder: Path, created: str,
                 say: Callable[[str], None], save: Callable[[HardwareReport], None]) -> None:
        """Keeps what a collection works with.

        Args:
            suite: The programs to run.
            launcher: Runs one program.
            probe: Reads the machine.
            redactor: Cleans every text a program printed.
            folder: An empty folder the programs write their results into.
            created: The time the report states, in ISO 8601.
            say: Tells the person at the machine what runs.
            save: Receives the report after every program, so that an interruption loses one.
        """
        self._suite = suite
        self._launcher = launcher
        self._probe = probe
        self._redactor = redactor
        self._folder = folder
        self._created = created
        self._say = say
        self._save = save

    def collect(self, options: CollectOptions = CollectOptions()) -> HardwareReport:
        """Returns the report of this machine.

        Raises:
            SuiteError: No device was found, or the options name a device or a program there is not.
        """
        programs = [program for program in self._suite.programs
                    if not options.programs or program.name in options.programs]
        missing = set(options.programs) - {program.name for program in programs}
        if missing:
            raise SuiteError(f"the suite has no program '{sorted(missing)[0]}'; the programs are "
                             + ", ".join(program.name for program in self._suite.programs))
        report = HardwareReport(self._created, self._suite.identity, self._probe.read(),
                                label=options.label)
        devices, unselected, problems = self._devices(options)
        report = dataclasses.replace(report, problems=problems, unselected=unselected)
        device_program = self._suite.device_program
        for device in devices:
            self._say(f"{device.name}")
            before, lost = self._characteristics(device, device_program.before_arguments, options)
            done = DeviceReport(device, before)
            whole = _noting(report, lost)
            report = _with(whole, done)
            self._save(report)
            for number, program in enumerate(programs, start=1):
                self._say(f"  [{number}/{len(programs)}] {program.name}")
                run = self._run(program.name, self._command(program.path, program.arguments),
                                device, options.limits)
                done = dataclasses.replace(done, programs=(*done.programs, run))
                report = _with(whole, done)
                self._save(report)
            after, lost = self._characteristics(device, device_program.after_arguments, options)
            report = _with(_noting(whole, lost), dataclasses.replace(done, after=after))
            self._save(report)
        return report

    def _devices(self, options: CollectOptions
                 ) -> tuple[list[Device], tuple[Device, ...], tuple[str, ...]]:
        """Returns the devices to run on and those not selected, both one per name, and problems."""
        program = self._suite.device_program
        ended, stream = self._launch(self._command(program.path, program.list_arguments), None,
                                     options.limits)
        if not stream.devices:
            last = "; ".join((*stream.errors, *ended.last_lines[-3:])) or "it printed nothing"
            meaning = exit_meaning(ended.code) if ended.code is not None else ""
            raise SuiteError(f"no device was found. {meaning or 'The device program said'}: {last}")
        wanted = [d for d in stream.devices if not options.devices or d.index in options.devices]
        missing = set(options.devices) - {device.index for device in wanted}
        if missing:
            raise SuiteError(f"there is no device {sorted(missing)[0]}; the devices are "
                             + ", ".join(f"{d.index} ({d.name})" for d in stream.devices))
        kept: dict[str, Device] = {}
        problems = list(stream.errors)
        for device in wanted:
            twin = kept.setdefault(device.name, device)
            if twin is not device:
                problems.append(f"device {device.index} was left out: it is a second entry of "
                                f"{device.name}, which device {twin.index} is measured as")
        unselected = {d.name: d for d in stream.devices if d.name not in kept}
        return ([self._nameless(device) for device in kept.values()],
                tuple(self._nameless(device) for device in unselected.values()),
                tuple(self._redactor.clean(problem) for problem in problems))

    def _nameless(self, device: Device) -> Device:
        """Returns *device* with the private texts cut out of what it states about itself."""
        return dataclasses.replace(device, facts={
            name: self._clean_fact(fact)
            for name, fact in device.facts.items()})

    def _clean_fact(self, fact: Fact) -> Fact:
        """Returns *fact* with the private texts cut out of a text or of each text in a list."""
        if isinstance(fact, tuple):
            return tuple(self._clean_fact(part) for part in fact)
        return self._redactor.clean(fact) if isinstance(fact, str) else fact

    def _characteristics(self, device: Device, arguments: Sequence[str],
                         options: CollectOptions
                         ) -> tuple[tuple[Characteristic, ...], tuple[str, ...]]:
        """Returns what the device program measures on *device*, and a text for each thing it lost."""
        program = self._suite.device_program
        self._say("  measuring the device")
        ended, stream = self._launch(self._command(program.path, arguments), device,
                                     options.limits)
        lost = [*stream.errors, *stream.problems]
        end = _end_of(ended, stream)
        if not (end.is_complete or stream.ended):
            meaning = exit_meaning(ended.code) if ended.code is not None else ""
            lost.append(": ".join(filter(None, (f"its measurement {end.value.replace('_', ' ')}",
                                                meaning or ended.stopped))))
        return stream.characteristics, tuple(
            self._redactor.clean(f"{device.name}: {text}") for text in lost)

    def _run(self, name: str, command: Sequence[str], device: Device,
             limits: RunLimits) -> ProgramRun:
        """Returns the run of one program on *device*."""
        ended, stream = self._launch(command, device, limits)
        end = _end_of(ended, stream)
        if not end.is_complete:
            self._say(f"      {end.value.replace('_', ' ')}")
        clean = self._redactor.clean
        return ProgramRun(
            program=name,
            end=end,
            seconds=round(ended.seconds, 3),
            exit_code=ended.code,
            exit_meaning=exit_meaning(ended.code) if ended.code is not None else "",
            measurements=stream.measurements,
            skips=tuple(dataclasses.replace(skip, reason=clean(skip.reason))
                        for skip in stream.skips),
            errors=tuple(clean(error) for error in (*stream.errors, *stream.problems,
                                                    *filter(None, (ended.stopped,)))),
            unfinished=stream.unfinished,
            last_lines=tuple(clean(line) for line in ended.last_lines)
            if end is not ProgramEnd.FINISHED else (),
            characteristics=stream.characteristics,
        )

    def _launch(self, command: Sequence[str], device: Device | None,
                limits: RunLimits) -> tuple[ProgramExit, ResultStream]:
        """Runs *command*, pinned to *device*, and returns how it ended and what it wrote."""
        path = self._folder / K_STREAM_FILE
        path.unlink(missing_ok=True)
        environment = {**self._suite.environment, K_STREAM_VARIABLE: str(path)}
        if device is not None:
            environment.update(device.selection)
        ended = self._launcher.run(command, self._suite.root, environment, path, limits)
        if not path.is_file():
            return ended, ResultStream()
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
            return ended, ResultStreamReader().read(text)
        except ReportFormatError as error:
            return ended, ResultStream(errors=(str(error),))

    def _command(self, path: object, arguments: Sequence[str]) -> list[str]:
        """Returns the command line of a program of the suite."""
        return [str(self._suite.root / str(path)), *arguments]


def _end_of(ended: ProgramExit, stream: ResultStream) -> ProgramEnd:
    """Returns how a program ended, by its exit and by what it wrote before it."""
    if ended.stopped:
        end = ProgramEnd.TIMED_OUT
    elif ended.code is None:
        end = ProgramEnd.NOT_STARTED
    else:
        end = program_end(ended.code)
    if end not in (ProgramEnd.TIMED_OUT, ProgramEnd.CRASHED) or not stream.ended:
        return end
    return ProgramEnd.FAILED if stream.errors else ProgramEnd.FAULT_AT_EXIT


def _noting(report: HardwareReport, problems: tuple[str, ...]) -> HardwareReport:
    """Returns *report* with *problems* after those it holds."""
    return dataclasses.replace(report, problems=(*report.problems, *problems))


def _with(report: HardwareReport, device: DeviceReport) -> HardwareReport:
    """Returns *report* with *device* after the devices it holds."""
    return dataclasses.replace(report, devices=(*report.devices, device))
