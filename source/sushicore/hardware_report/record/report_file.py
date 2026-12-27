# report_file.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads and writes a hardware report as one JSON file.

The format is in docs/reference/HARDWARE_REPORT.md.
"""

from __future__ import annotations

import json
from typing import Any

from ..errors import ReportFormatError
from .json_fields import JsonFields
from .model import (
    Cache, DeviceReport, DisplayAdapter, HardwareReport, Machine, Processor, ProgramEnd,
    ProgramRun, SuiteIdentity,
)
from .row_codec import (
    K_CHARACTERISTIC_KEYS, K_DEVICE_KEYS, K_MEASUREMENT_KEYS, K_ROW_NAME_KEYS, K_SKIP_KEYS,
    characteristic_from_json, characteristic_to_json, device_from_json, device_to_json,
    measurement_from_json, measurement_to_json, row_name_from_json, row_name_to_json,
    skip_from_json, skip_to_json,
)

K_REPORT_FORMAT = "sushi.hardware_report"
K_REPORT_VERSION = 2
#: What the name of a report file ends with.
K_REPORT_SUFFIX = ".hwreport.json"

K_REPORT_KEYS = ("format", "format_version", "created", "label", "suite", "machine", "devices",
                 "unselected", "problems")
K_SUITE_KEYS = ("project", "version", "revision")
K_MACHINE_KEYS = ("system", "system_version", "processor", "memory_bytes", "memory_mhz",
                  "memory_modules", "adapters", "on_battery")
K_PROCESSOR_KEYS = ("name", "vendor", "architecture", "cores", "threads", "max_mhz", "caches",
                    "features")
K_ADAPTER_KEYS = ("name", "vendor_id", "device_id", "driver")
K_DEVICE_REPORT_KEYS = ("device", "before", "after", "programs")
K_PROGRAM_KEYS = ("program", "end", "seconds", "exit_code", "exit_meaning", "measurements", "skips",
                  "errors", "unfinished", "last_lines", "characteristics")


def write_report(report: HardwareReport) -> str:
    """Returns *report* as the text of a report file, one row to a line."""
    document = {
        "format": K_REPORT_FORMAT,
        "format_version": K_REPORT_VERSION,
        "created": report.created,
        "label": report.label,
        "suite": {"project": report.suite.project, "version": report.suite.version,
                  "revision": report.suite.revision},
        "machine": _machine_to_json(report.machine),
        "devices": [_device_report_to_json(device) for device in report.devices],
        "unselected": [device_to_json(device) for device in report.unselected],
        "problems": list(report.problems),
    }
    return _rows_on_lines(document) + "\n"


def read_report(text: str) -> HardwareReport:
    """Returns the report a file's *text* holds.

    Raises:
        ReportFormatError: The text is no report, is of an unknown version or misses a member.
    """
    try:
        document: Any = json.loads(text)
    except ValueError as error:
        raise ReportFormatError(f"not JSON: {error}") from error
    if not isinstance(document, dict) or document.get("format") != K_REPORT_FORMAT:
        raise ReportFormatError(f"not a hardware report: 'format' is not '{K_REPORT_FORMAT}'")
    if document.get("format_version") == 1:
        document = _version_1_to_2(document)
    version = document.get("format_version")
    if version != K_REPORT_VERSION:
        raise ReportFormatError(
            f"the report is version {version}, and this reader reads up to {K_REPORT_VERSION}")
    fields = JsonFields(document, "report", K_REPORT_KEYS)
    suite = fields.child("suite", K_SUITE_KEYS)
    return HardwareReport(
        created=fields.text("created"),
        label=fields.text("label"),
        suite=SuiteIdentity(*(suite.text(key) for key in K_SUITE_KEYS)),
        machine=_machine_from_json(fields.child("machine", K_MACHINE_KEYS)),
        devices=tuple(_device_report_from_json(device)
                      for device in fields.children("devices", K_DEVICE_REPORT_KEYS)),
        problems=fields.texts("problems"),
        unselected=tuple(map(device_from_json, fields.children("unselected", K_DEVICE_KEYS))),
    )


def _version_1_to_2(document: dict[str, Any]) -> dict[str, Any]:
    """Returns a version 1 *document* as version 2.

    Version 2 also names the unselected devices and what a program saw of its device.
    """
    devices = [{**device, "programs": [{**run, "characteristics": []}
                                       for run in device.get("programs", ())]}
               for device in document.get("devices", ())]
    return {**document, "format_version": 2, "unselected": [], "devices": devices}


def _machine_to_json(machine: Machine) -> dict[str, Any]:
    """Returns the object of the machine."""
    processor = machine.processor
    return {
        "system": machine.system,
        "system_version": machine.system_version,
        "processor": {
            "name": processor.name, "vendor": processor.vendor,
            "architecture": processor.architecture, "cores": processor.cores,
            "threads": processor.threads, "max_mhz": processor.max_mhz,
            "caches": [{"level": c.level, "size_bytes": c.size_bytes} for c in processor.caches],
            "features": list(processor.features),
        },
        "memory_bytes": machine.memory_bytes,
        "memory_mhz": machine.memory_mhz,
        "memory_modules": machine.memory_modules,
        "adapters": [{"name": a.name, "vendor_id": a.vendor_id, "device_id": a.device_id,
                      "driver": a.driver} for a in machine.adapters],
        "on_battery": machine.on_battery,
    }


def _machine_from_json(fields: JsonFields) -> Machine:
    """Returns the machine an object holds."""
    processor = fields.child("processor", K_PROCESSOR_KEYS)
    return Machine(
        system=fields.text("system"),
        system_version=fields.text("system_version"),
        processor=Processor(
            name=processor.text("name"), vendor=processor.text("vendor"),
            architecture=processor.text("architecture"), cores=processor.whole("cores"),
            threads=processor.whole("threads"), max_mhz=processor.whole("max_mhz"),
            caches=tuple(Cache(cache.whole("level"), cache.whole("size_bytes"))
                         for cache in processor.children("caches", ("level", "size_bytes"))),
            features=processor.texts("features"),
        ),
        memory_bytes=fields.whole("memory_bytes"),
        memory_mhz=fields.whole("memory_mhz"),
        memory_modules=fields.whole("memory_modules"),
        adapters=tuple(DisplayAdapter(*(adapter.text(key) for key in K_ADAPTER_KEYS))
                       for adapter in fields.children("adapters", K_ADAPTER_KEYS)),
        on_battery=fields.flag("on_battery") if fields.has("on_battery") else None,
    )


def _device_report_to_json(report: DeviceReport) -> dict[str, Any]:
    """Returns the object of everything measured on one device."""
    return {
        "device": device_to_json(report.device),
        "before": [characteristic_to_json(measured) for measured in report.before],
        "after": [characteristic_to_json(measured) for measured in report.after],
        "programs": [_program_to_json(run) for run in report.programs],
    }


def _device_report_from_json(fields: JsonFields) -> DeviceReport:
    """Returns everything measured on one device."""
    return DeviceReport(
        device=device_from_json(fields.child("device", K_DEVICE_KEYS)),
        before=tuple(map(characteristic_from_json,
                         fields.children("before", K_CHARACTERISTIC_KEYS))),
        after=tuple(map(characteristic_from_json,
                        fields.children("after", K_CHARACTERISTIC_KEYS))),
        programs=tuple(map(_program_from_json, fields.children("programs", K_PROGRAM_KEYS))),
    )


def _program_to_json(run: ProgramRun) -> dict[str, Any]:
    """Returns the object of one program's run."""
    return {
        "program": run.program,
        "end": run.end.value,
        "seconds": run.seconds,
        "exit_code": run.exit_code,
        "exit_meaning": run.exit_meaning,
        "measurements": [measurement_to_json(row) for row in run.measurements],
        "skips": [skip_to_json(skip) for skip in run.skips],
        "errors": list(run.errors),
        "unfinished": None if run.unfinished is None else row_name_to_json(run.unfinished),
        "last_lines": list(run.last_lines),
        "characteristics": [characteristic_to_json(seen) for seen in run.characteristics],
    }


def _program_from_json(fields: JsonFields) -> ProgramRun:
    """Returns the run of one program an object holds."""
    end = fields.text("end")
    if end not in set(ProgramEnd):
        raise ReportFormatError(f"'{end}' is no end of a program")
    return ProgramRun(
        program=fields.text("program"),
        end=ProgramEnd(end),
        seconds=fields.number("seconds"),
        exit_code=fields.whole("exit_code") if fields.has("exit_code") else None,
        exit_meaning=fields.text("exit_meaning"),
        measurements=tuple(map(measurement_from_json,
                               fields.children("measurements", K_MEASUREMENT_KEYS))),
        skips=tuple(map(skip_from_json, fields.children("skips", K_SKIP_KEYS))),
        errors=fields.texts("errors"),
        unfinished=(row_name_from_json(fields.child("unfinished", K_ROW_NAME_KEYS))
                    if fields.has("unfinished") else None),
        last_lines=fields.texts("last_lines"),
        characteristics=tuple(map(characteristic_from_json, fields.children(
            "characteristics", K_CHARACTERISTIC_KEYS))),
    )


def _rows_on_lines(value: Any, indent: str = "") -> str:
    """Returns JSON text where an object with no object inside it takes one line."""
    if isinstance(value, dict) and any(_holds_objects(item) for item in value.values()):
        inner = indent + " "
        members = (f"{inner}{json.dumps(key)}: {_rows_on_lines(item, inner)}"
                   for key, item in value.items())
        return "{\n" + ",\n".join(members) + f"\n{indent}}}"
    if isinstance(value, list) and _holds_objects(value):
        inner = indent + " "
        items = (inner + _rows_on_lines(item, inner) for item in value)
        return "[\n" + ",\n".join(items) + f"\n{indent}]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def _holds_objects(value: Any) -> bool:
    """Returns whether *value* is a list with an object in it, or an object with one in it."""
    if isinstance(value, list):
        return any(isinstance(item, dict) for item in value)
    return isinstance(value, dict) and any(isinstance(item, (dict, list)) for item in value.values())
