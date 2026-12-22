# map_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Renders a dependency map as one self-contained HTML page."""

from __future__ import annotations

import html
import json
import posixpath
from importlib import resources
from typing import Any, final

from .dependency_analysis import DependencyAnalysis, Relation
from .model import RepositoryMap


K_FOLDER, K_MODULE, K_FILE = 0, 1, 2
#: The page's scripts, in the order one may use another; `app.js` starts the page.
K_SCRIPTS = (
    "tree.js", "outline.js", "nest.js", "levels.js", "reduction.js", "graph.js", "arrangement.js",
    "camera.js", "ink.js", "dots.js", "grounds.js", "edges.js", "labels.js", "renderer.js",
    "hit_test.js", "navigation.js", "unplug.js", "markdown.js", "panel.js", "pointer.js",
    "search.js", "toolbar.js", "controls.js", "app.js",
)


@final
class MapPage:
    """Writes the dependency graph of one repository; the page needs no server and no network."""

    def __init__(self, repository: RepositoryMap) -> None:
        """Keeps the repository to draw."""
        self._repository = repository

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
        """Returns what the page's script reads: the tree, the edges, the pages and the problems."""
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
        analysis = DependencyAnalysis(repository)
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
            "problems": {
                "cycles": [[index[d] for d in group] for group in analysis.cycles()],
                "undeclared": [self._row(index, r, r.first_include) for r in analysis.undeclared()],
                "unused": [
                    self._row(index, r, r.link.where if r.link else None) for r in analysis.unused()
                ],
            },
        }

    def _row(self, index: dict[str, int], relation: Relation, where: object) -> list[Any]:
        """Returns one problem as the script reads it: both ends and the line that shows it."""
        return [index[relation.source], index[relation.target], str(where)]

    def _asset(self, name: str) -> str:
        """Returns the text of one file of the package's `assets` folder."""
        return (resources.files(__package__) / "assets" / name).read_text(encoding="utf-8")
