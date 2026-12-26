# test_report_page.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the page reports are drawn on, its scripts through Node.js."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from importlib import resources
from pathlib import Path

import pytest

from sushicore.hardware_report.analyse.diagnosis import diagnose
from sushicore.hardware_report.analyse.report_page import ReportPage

from ..sample_report import device, fleet, row, run

pytestmark = pytest.mark.medium

K_SCRIPT_TESTS = sorted((Path(__file__).parent / "test_report_page").glob("test_*.js"))


def _page(name: str = "Alpha", title: str = "Hardware report") -> str:
    """Returns the page of one device with one row."""
    sample = fleet(device(run(row(seconds=(2.0, 2.0))), name=name))
    return ReportPage(sample, diagnose(sample), title).render()


def test_the_page_fills_every_placeholder():
    """Returns a page with the title, the style, the scripts and the data in place."""
    page = _page(title="A & B")
    assert "<title>A &amp; B</title>" in page
    assert not re.search(r"__[A-Z]+__", page)


def test_the_page_carries_every_script_of_the_assets_folder():
    """Puts each script file of the package in the page, so that none is left out of it."""
    assets = resources.files("sushicore.hardware_report.analyse") / "assets"
    page = _page()
    assert [f.name for f in assets.iterdir()
            if f.name.endswith(".js") and f.read_text(encoding="utf-8") not in page] == []


def test_the_page_asks_nothing_of_the_network():
    """Holds no address to load from; the one address in it names the SVG standard."""
    addresses = set(re.findall(r"https?://[^\s\"'<>)]+", _page()))
    assert {a for a in addresses if "github.com/SushiSystems" not in a} == {"http://www.w3.org/2000/svg"}


def test_a_device_name_cannot_close_the_data_block():
    """Escapes a closing script tag that a report from elsewhere holds."""
    page = _page(name="</script><script>alert(1)</script>")
    data = page.split('type="application/json">')[1].split("</script>")[0]
    assert json.loads(data)["devices"][0]["label"] == "</script><script>alert(1)</script>"


@pytest.mark.parametrize("suite", K_SCRIPT_TESTS, ids=lambda path: path.stem)
def test_page_script_rules_hold(suite: Path) -> None:
    """Fails with Node's report when a rule of the page script *suite* does not hold."""
    node = shutil.which("node")
    if node is None:
        pytest.fail("Node.js is not on PATH, and the tests of the report page need it; see NOTICE.md")
    done = subprocess.run(
        [node, "--test", str(suite)], capture_output=True, text=True, encoding="utf-8", timeout=9,
    )
    assert done.returncode == 0, done.stdout + done.stderr
