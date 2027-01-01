# row_codec.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Turns the rows both file formats share into JSON objects and back."""

from __future__ import annotations

from typing import Any

from ..errors import ReportFormatError
from .json_fields import JSONFields
from .model import Characteristic, Cost, Device, Fact, Measurement, RowName, Skip

K_ROW_NAME_KEYS = ("operation", "dtype", "size")
K_COST_KEYS = ("operations", "read_bytes", "written_bytes")
K_MEASUREMENT_KEYS = (
    *K_ROW_NAME_KEYS, "wall_s", "device_s", "work", "rate_unit", "rate_scale", "cost",
    "dispatches", "kernels", "variants", "matrix_unit", "full_speed",
)
K_SKIP_KEYS = ("operation", "dtype", "reason")
K_CHARACTERISTIC_KEYS = ("name", "unit", "value", "dtype", "size", "samples")
K_DEVICE_KEYS = ("index", "name", "selection", "facts")


def row_name_to_json(name: RowName) -> dict[str, Any]:
    """Returns the members that name a row."""
    return {"operation": name.operation, "dtype": name.dtype, "size": name.size}


def row_name_from_json(fields: JSONFields) -> RowName:
    """Returns the row the members name."""
    return RowName(fields.text("operation"), fields.text("dtype"), fields.whole("size"))


def measurement_to_json(row: Measurement) -> dict[str, Any]:
    """Returns a row's object; an absent cost is null."""
    cost = None if row.cost is None else {
        "operations": row.cost.operations,
        "read_bytes": row.cost.read_bytes,
        "written_bytes": row.cost.written_bytes,
    }
    return {
        **row_name_to_json(row.name),
        "wall_s": list(row.wall_s),
        "device_s": list(row.device_s),
        "work": row.work,
        "rate_unit": row.rate_unit,
        "rate_scale": row.rate_scale,
        "cost": cost,
        "dispatches": row.dispatches,
        "kernels": list(row.kernels),
        "variants": list(row.variants),
        "matrix_unit": row.matrix_unit,
        "full_speed": row.full_speed,
    }


def measurement_from_json(fields: JSONFields) -> Measurement:
    """Returns the row an object holds; without `matrix_unit` it used none, and without
    `full_speed` nobody looked whether the device slowed down.

    Raises:
        ReportFormatError: A member is missing or mistyped, or the row holds no sample.
    """
    cost = None
    if fields.has("cost"):
        stated = fields.child("cost", K_COST_KEYS)
        cost = Cost(*(stated.number(key) for key in K_COST_KEYS))
    row = Measurement(
        name=row_name_from_json(fields),
        wall_s=fields.numbers("wall_s"),
        device_s=fields.numbers("device_s"),
        work=fields.number("work"),
        rate_unit=fields.text("rate_unit"),
        rate_scale=fields.number("rate_scale"),
        cost=cost,
        dispatches=fields.number("dispatches"),
        kernels=fields.texts("kernels"),
        variants=fields.texts("variants"),
        matrix_unit=fields.has("matrix_unit") and fields.flag("matrix_unit"),
        full_speed=not fields.has("full_speed") or fields.flag("full_speed"),
    )
    if not row.wall_s:
        raise ReportFormatError(f"the row {row.name.operation} {row.name.dtype} holds no sample")
    return row


def skip_to_json(skip: Skip) -> dict[str, Any]:
    """Returns the object of a skipped row."""
    return {"operation": skip.operation, "dtype": skip.dtype, "reason": skip.reason}


def skip_from_json(fields: JSONFields) -> Skip:
    """Returns the skipped row an object holds."""
    return Skip(*(fields.text(key) for key in K_SKIP_KEYS))


def characteristic_to_json(measured: Characteristic) -> dict[str, Any]:
    """Returns the object of one measured property."""
    return {
        "name": measured.name,
        "unit": measured.unit,
        "value": measured.value,
        "dtype": measured.dtype,
        "size": measured.size,
        "samples": list(measured.samples),
    }


def characteristic_from_json(fields: JSONFields) -> Characteristic:
    """Returns the measured property an object holds."""
    return Characteristic(
        name=fields.text("name"),
        unit=fields.text("unit"),
        value=fields.number("value"),
        dtype=fields.text("dtype") if fields.has("dtype") else None,
        size=fields.whole("size") if fields.has("size") else None,
        samples=fields.numbers("samples"),
    )


def device_to_json(device: Device) -> dict[str, Any]:
    """Returns the object of a device; a fact that is a list becomes a JSON array."""
    facts = {key: list(value) if isinstance(value, tuple) else value
             for key, value in device.facts.items()}
    return {"index": device.index, "name": device.name,
            "selection": dict(device.selection), "facts": facts}


def device_from_json(fields: JSONFields) -> Device:
    """Returns the device an object holds.

    Raises:
        ReportFormatError: A selection is no text, or a fact is an object, null or a list of either.
    """
    selection = fields.mapping("selection")
    if not all(isinstance(value, str) for value in selection.values()):
        raise ReportFormatError(f"the selection of device {fields.text('name')} holds no text")
    facts = {key: _fact(key, value) for key, value in fields.mapping("facts").items()}
    return Device(fields.whole("index"), fields.text("name"), selection, facts)


def _fact(key: str, value: Any) -> Fact:
    """Returns *value* as the fact *key* holds."""
    if isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list) and all(isinstance(item, (int, float, str)) for item in value):
        return tuple(value)
    raise ReportFormatError(f"the fact '{key}' is not a number, a text, a flag or a list of them")
