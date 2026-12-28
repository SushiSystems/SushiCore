# strong_groups.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Finds the groups of a directed graph whose members all reach each other."""

from __future__ import annotations

from collections.abc import Iterable, Mapping


def strong_groups(graph: Mapping[str, Iterable[str]]) -> list[list[str]]:
    """Returns the strongly connected components of *graph*, by Tarjan's algorithm."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    stacked: set[str] = set()
    groups: list[list[str]] = []
    for root in graph:
        if root in index:
            continue
        walk = [(root, iter(graph.get(root, ())))]
        index[root] = low[root] = len(index)
        stack.append(root)
        stacked.add(root)
        while walk:
            node, children = walk[-1]
            for child in children:
                if child not in index:
                    index[child] = low[child] = len(index)
                    stack.append(child)
                    stacked.add(child)
                    walk.append((child, iter(graph.get(child, ()))))
                    break
                if child in stacked:
                    low[node] = min(low[node], index[child])
            else:
                walk.pop()
                if walk:
                    parent = walk[-1][0]
                    low[parent] = min(low[parent], low[node])
                if low[node] == index[node]:
                    group: list[str] = []
                    while not group or group[-1] != node:
                        group.append(stack.pop())
                        stacked.discard(group[-1])
                    groups.append(group)
    return groups
