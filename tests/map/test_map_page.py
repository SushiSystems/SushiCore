# test_map_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the page a dependency map is drawn on, its scripts through Node.js."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

import pytest

from sushicore.map.accepted_findings import SortedFindings
from sushicore.map.map_page import MapPage
from sushicore.map.problem_finder import K_RULES, find_problems

from .sample_repository import evidence_of


K_SCRIPT_TESTS = sorted((Path(__file__).parent / "test_map_page").glob("test_*.js"))


def _page(contents: dict[str, str] | None = None) -> MapPage:
    """Returns the page of *contents*, or of the two-tier sample."""
    evidence = evidence_of(contents)
    return MapPage(evidence, K_RULES, SortedFindings(tuple(find_problems(evidence))))


@pytest.mark.small
def test_payload_marks_module_folders_and_files():
    """Gives a module folder kind 1 and a file kind 2, under the folder that holds it."""
    nodes = _page().payload()["nodes"]
    kinds = {(nodes[parent][1], name): kind for parent, name, kind in nodes[1:]}
    assert kinds["modules", "core"] == 1
    assert kinds["include", "core"] == 0
    assert kinds["app", "main.cpp"] == 2


@pytest.mark.small
def test_payload_points_every_edge_at_nodes():
    """Writes includes and links as node numbers the script can index with."""
    payload = _page().payload()
    names = [node[1] for node in payload["nodes"]]
    links = {(names[a], names[b]) for a, b, _ in payload["links"]}
    assert links == {("scene", "core"), ("audio", "core"), ("app", "scene")}


@pytest.mark.small
def test_payload_points_a_finding_at_the_line_that_shows_it():
    """Writes the unused link of the sample with the nodes of both modules and of the CMake file."""
    payload = _page().payload()
    names = [node[1] for node in payload["nodes"]]
    (unused,) = [
        finding for finding in payload["findings"] if finding["rule"] == "unused-dependency"
    ]
    assert [names[node] for node in unused["nodes"]] == ["audio", "core"]
    assert [(names[file], line) for file, line in unused["where"]] == [("CMakeLists.txt", 1)]


@pytest.mark.small
def test_payload_lists_the_tier_folders_highest_first():
    """Turns the declared order around, the way the map is read, and leaves an absent tier out."""
    contents = {
        "tools/settings.py": 'K_TIER_ORDER = ("low", "none", "high")\n',
        "modules/low/a/CMakeLists.txt": "acme_add_module(NAME a)\n",
        "modules/high/b/CMakeLists.txt": "acme_add_module(NAME b)\n",
    }
    payload = _page(contents).payload()
    assert [payload["nodes"][node][1] for node in payload["tiers"]] == ["high", "low"]


@pytest.mark.small
def test_payload_marks_an_accepted_finding_with_its_reason():
    """Sends an accepted finding to the page with why it is kept, and an open one with nothing."""
    evidence = evidence_of()
    kept, *rest = find_problems(evidence)
    findings = SortedFindings(tuple(rest), ((kept, "on purpose"),))
    sent = MapPage(evidence, K_RULES, findings).payload()["findings"]
    assert [one["accepted"] for one in sent] == [""] * len(rest) + ["on purpose"]
    assert sent[-1]["names"] == list(kept.names)


@pytest.mark.medium
def test_render_fills_every_placeholder():
    """Returns a page with the title, the style, the script and the data in place."""
    page = _page().render()
    assert "<title>sample map</title>" in page
    assert not any(mark in page for mark in ("__STYLE__", "__SCRIPT__", "__DATA__", "__TITLE__"))


@pytest.mark.medium
def test_render_carries_every_script_of_the_assets_folder():
    """Puts each script file of the package in the page, so that none is left out of it."""
    scripts = [f for f in (resources.files("sushicore.map") / "assets").iterdir() if f.name.endswith(".js")]
    page = _page().render()
    assert scripts
    assert [f.name for f in scripts if f.read_text(encoding="utf-8") not in page] == []


@pytest.mark.medium
def test_render_starts_the_page_after_its_last_class():
    """Calls the application only once every class a script declares has been read."""
    page = _page().render()
    assert page.rindex("\nclass ") < page.index("new App(")


@pytest.mark.medium
def test_render_keeps_a_document_from_closing_the_data_block():
    """Escapes a closing script tag that a README contains."""
    page = _page({"README.md": "</script><script>alert(1)</script>"}).render()
    assert r"<\/script><script>alert(1)<\/script>" in page


@pytest.mark.medium
@pytest.mark.parametrize("suite", K_SCRIPT_TESTS, ids=lambda path: path.stem)
def test_page_script_rules_hold(suite: Path, check_script_suite) -> None:
    """Fails with Node's report when a rule of the page script *suite* does not hold."""
    check_script_suite(suite)
