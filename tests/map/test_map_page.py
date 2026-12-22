# test_map_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the page a dependency map is drawn on, its scripts through Node.js."""

from __future__ import annotations

import shutil
import subprocess
from importlib import resources
from pathlib import Path

import pytest

from sushicore.map.map_builder import MapBuilder
from sushicore.map.map_page import MapPage

from .sample_repository import MemoryRepositoryFiles, two_tier_sample


pytestmark = pytest.mark.medium

K_SCRIPT_TESTS = sorted((Path(__file__).parent / "test_map_page").glob("test_*.js"))


def _page(contents: dict[str, str] | None = None) -> MapPage:
    """Returns the page of *contents*, or of the two-tier sample."""
    files = MemoryRepositoryFiles(two_tier_sample() if contents is None else contents)
    return MapPage(MapBuilder(files, "sample").build())


def test_payload_marks_module_folders_and_files():
    """Gives a module folder kind 1 and a file kind 2, under the folder that holds it."""
    nodes = _page().payload()["nodes"]
    kinds = {(nodes[parent][1], name): kind for parent, name, kind in nodes[1:]}
    assert kinds["modules", "core"] == 1
    assert kinds["include", "core"] == 0
    assert kinds["app", "main.cpp"] == 2


def test_payload_points_every_edge_at_nodes():
    """Writes includes and links as node numbers the script can index with."""
    payload = _page().payload()
    names = [node[1] for node in payload["nodes"]]
    links = {(names[a], names[b]) for a, b, _ in payload["links"]}
    assert links == {("scene", "core"), ("audio", "core"), ("app", "scene")}


def test_payload_carries_the_problems():
    """Includes the unused link of the sample with the CMake line that declares it."""
    unused = _page().payload()["problems"]["unused"]
    assert [row[2] for row in unused] == ["modules/audio/CMakeLists.txt:1"]


def test_render_fills_every_placeholder():
    """Returns a page with the title, the style, the script and the data in place."""
    page = _page().render()
    assert "<title>sample map</title>" in page
    assert not any(mark in page for mark in ("__STYLE__", "__SCRIPT__", "__DATA__", "__TITLE__"))


def test_render_carries_every_script_of_the_assets_folder():
    """Puts each script file of the package in the page, so that none is left out of it."""
    scripts = [f for f in (resources.files("sushicore.map") / "assets").iterdir() if f.name.endswith(".js")]
    page = _page().render()
    assert scripts
    assert [f.name for f in scripts if f.read_text(encoding="utf-8") not in page] == []


def test_render_starts_the_page_after_its_last_class():
    """Calls the application only once every class a script declares has been read."""
    page = _page().render()
    assert page.rindex("\nclass ") < page.index("new App(")


def test_render_keeps_a_document_from_closing_the_data_block():
    """Escapes a closing script tag that a README contains."""
    page = _page({"README.md": "</script><script>alert(1)</script>"}).render()
    assert r"<\/script><script>alert(1)<\/script>" in page


@pytest.mark.parametrize("suite", K_SCRIPT_TESTS, ids=lambda path: path.stem)
def test_page_script_rules_hold(suite: Path) -> None:
    """Fails with Node's report when a rule of the page script *suite* does not hold."""
    node = shutil.which("node")
    if node is None:
        pytest.fail("Node.js is not on PATH, and the tests of the map page need it; see NOTICE.md")
    run = subprocess.run(
        [node, "--test", str(suite)], capture_output=True, text=True, encoding="utf-8", timeout=9,
    )
    assert run.returncode == 0, run.stdout + run.stderr
