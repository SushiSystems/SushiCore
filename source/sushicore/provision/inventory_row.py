# inventory_row.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Defines the rows of the inventory table and the statuses they carry."""

from __future__ import annotations

K_OK = "OK"
K_MISSING = "MISSING"
K_NOT_NEEDED = "NOT NEEDED"

#: One row: component, status, owner, detail.
InventoryRow = tuple[str, str, str, str]
