# map_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Renders a dependency map as one self-contained HTML page."""

from __future__ import annotations

import html
import json
import posixpath
from collections.abc import Sequence
from importlib import resources
from typing import Any, final

from .accepted_findings import SortedFindings
from .evidence import Evidence
from .finding import Finding, FindingRule
from .problem_report import rule_payload
from .tier_order import K_MODULES_FOLDER


K_FOLDER, K_MODULE, K_FILE = 0, 1, 2
#: The page's scripts, in the order one may use another; `app.js` starts the page.
K_SCRIPTS = (
    "tree.js", "outline.js", "layers.js", "sheet.js", "blocks.js", "relations.js", "camera.js",
    "ink.js", "lettering.js", "threads.js", "board.js", "map_scene.js", "flight.js", "pointer.js",
    "markdown.js", "findings.js", "map_view.js", "focus_page.js", "focus_arrows.js", "focus_view.js",
    "matrix_view.js", "findings_list.js", "trail.js", "panel.js", "screen.js", "journey.js", "spotlight.js", "unplug.js", "search.js",
    "controls.js", "app.js",
)


@final
class MapPage:
    """Writes the dependency graph of one repository; the page needs no server and no network."""

    def __init__(
        self, evidence: Evidence, rules: Sequence[FindingRule], findings: SortedFindings
    ) -> None:
        """Keeps the repository to draw, the *rules* that ran over it and what they found."""
        self._evidence = evidence
        self._repository = evidence.repository
        self._rules = rules
        self._findings = findings

    def render(self) -> str:
        """Returns the whole page as HTML text."""
        parts = {
            "__TITLE__": html.escape(f"{self._repository.name} map"),
            "__STYLE__": self._asset("page.css"),
            "__SCRIPT__": "\n".join(self._asset(name) for name in K_SCRIPTS),
        }
        page = self._asset("page.html")
        for placeholder, text in parts.items():
            page = page.replace(placeholder, text, 1)
        payload = json.dumps(self.payload(), separators=(",", ":"), ensure_ascii=False)
        return page.replace("__DATA__", payload.replace("</", "<\\/"), 1)

    def payload(self) -> dict[str, Any]:
        """Returns what the page's script reads: the tree, the edges, the pages and the findings."""
        repository = self._repository
        nodes: list[list[Any]] = [[-1, "", K_FOLDER]]
        index: dict[str, int] = {"": 0}

        def node_of(path: str, kind: int) -> int:
            """Returns the number of the node at *path*, adding it and its folders when new."""
            found = index.get(path)
            if found is None:
                parent = node_of(posixpath.dirname(path), K_FOLDER)
                found = index[path] = len(nodes)
                nodes.append([parent, posixpath.basename(path), kind])
            return found

        for path in repository.files:
            node_of(path, K_FILE)
        modules = []
        for directory, module in repository.modules.items():
            number = node_of(directory, K_FOLDER)
            nodes[number][2] = K_MODULE
            modules.append(
                {"node": number, "kind": module.kind.value, "targets": list(module.targets)}
            )
        return {
            "repository": repository.name,
            "nodes": nodes,
            "modules": modules,
            "includes": [[index[i.source], index[i.target], i.line] for i in repository.includes],
            "links": [
                [index[link.source], index[link.target], str(link.where)]
                for link in repository.links
                if link.direct
            ],
            "briefs": repository.briefs,
            "documents": repository.documents,
            "changes": [[index[d], count] for d, count in self._evidence.changes.items()],
            "tiers": self._tiers(index),
            "rules": [rule_payload(rule) for rule in self._rules],
            "findings": [self._finding(index, one, "") for one in self._findings.standing]
            + [self._finding(index, one, reason) for one, reason in self._findings.accepted],
        }

    def _tiers(self, index: dict[str, int]) -> list[int]:
        """Returns the nodes of the declared tier folders, the highest tier first."""
        folders = (f"{K_MODULES_FOLDER}/{tier}" for tier in reversed(self._repository.tiers.tiers))
        return [index[folder] for folder in folders if folder in index]

    def _finding(self, index: dict[str, int], finding: Finding, accepted: str) -> dict[str, Any]:
        """Returns one finding as the script reads it; *accepted* is why it is kept, or empty."""
        return {
            "rule": finding.card.name,
            "nodes": [index[directory] for directory in finding.modules],
            "message": finding.message,
            "where": [[index[location.path], location.line] for location in finding.where],
            "names": list(finding.names),
            "accepted": accepted,
        }

    def _asset(self, name: str) -> str:
        """Returns the text of one file of the package's `assets` folder."""
        return (resources.files(__package__) / "assets" / name).read_text(encoding="utf-8")
