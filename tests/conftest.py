# conftest.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Shared fixtures for the whole suite, and the size rules every test follows."""

import shutil
import subprocess
from pathlib import Path
from typing import Callable

import pytest
import typer.rich_utils  # noqa: F401  Loaded at collection, so no small test pays for its import.
from rich.color import Color
from rich.style import Style

from sushicore.provision import home
from sushicore.provision.dependency_home import DEFAULT_HOME


def _clear_caches(owner: type) -> None:
    """Clear every functools cache on ``owner``."""
    for name in dir(owner):
        clear = getattr(getattr(owner, name, None), "cache_clear", None)
        if clear is not None:
            clear()


@pytest.fixture(autouse=True)
def _leave_the_real_console_alone(monkeypatch):
    """Replace the virtual terminal switch, so no test changes the console it runs in."""
    monkeypatch.setattr(
        "sushicore.windows_console.enable_virtual_terminal", lambda *args, **kwargs: False,
    )


@pytest.fixture(scope="session")
def _session_machine_root(tmp_path_factory) -> str:
    """Return one temporary folder for the session, standing in for the machine's dependency root."""
    return str(tmp_path_factory.mktemp("machine-root"))


@pytest.fixture(autouse=True)
def _no_machine_dependency_root(_session_machine_root, monkeypatch):
    """Point ``SUSHISYSTEMS_HOME`` away from the machine's root, without a temporary folder per test."""
    monkeypatch.setenv("SUSHISYSTEMS_HOME", _session_machine_root)


@pytest.fixture(autouse=True)
def _clear_shared_style_cache():
    """Clear, after each test, the styles and colours Rich caches for one colour system."""
    yield
    _clear_caches(Style)
    _clear_caches(Color)


@pytest.fixture
def check_script_suite() -> Callable[[Path], None]:
    """Return what fails with the report of Node.js when a rule of a page's scripts does not hold."""
    def check(suite: Path) -> None:
        """Run the test file *suite* in Node.js."""
        node = shutil.which("node")
        if node is None:
            pytest.fail("Node.js is not on PATH, and the tests of a page's scripts need it; see "
                        "NOTICE.md")
        done = subprocess.run([node, "--test", str(suite)], capture_output=True, text=True,
                              encoding="utf-8", timeout=9)
        assert done.returncode == 0, done.stdout + done.stderr
    return check


@pytest.fixture
def provision_home(tmp_path, monkeypatch):
    """Point the dependency root at a temporary directory."""
    root = tmp_path / "sushisystems"
    monkeypatch.setenv(home.ENV_HOME, str(root))
    monkeypatch.delenv("SUSHISTACK_HOME", raising=False)
    monkeypatch.delenv("SUSHISTACK_DEPS_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    DEFAULT_HOME.bind(None)
    yield root
    DEFAULT_HOME.bind(None)


K_SIZE_TIMEOUTS = {"small": 1, "medium": 10, "large": 120}


def _sizes_of(item: pytest.Item) -> list[str]:
    """Return the size labels *item* carries, one entry per label."""
    return [mark.name for mark in item.iter_markers() if mark.name in K_SIZE_TIMEOUTS]


def _refuse_process(_process: subprocess.Popen, args: object = None, *_rest: object,
                    **_options: object) -> None:
    """Fail the running test and name the command it was about to start."""
    pytest.fail(f"a small test starts no process, and this one starts {args}: mark it medium, or "
                "give the code under test a runner that starts none")


@pytest.fixture(autouse=True)
def _keep_small_tests_in_one_process(request, monkeypatch):
    """Fail a small test that starts a process, which a busy machine keeps past its timeout."""
    if "small" in _sizes_of(request.node):
        monkeypatch.setattr(subprocess.Popen, "__init__", _refuse_process)


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Fail collection on a wrong size, and give each test the timeout of its own.

    A test carries exactly one size, and a small one takes no folder on the disk.
    """
    wrong = [f"{item.nodeid}: {_sizes_of(item) or 'no size'}"
             for item in items if len(_sizes_of(item)) != 1]
    if wrong:
        listing = ", ".join(wrong)
        raise pytest.UsageError(f"every test carries exactly one size: {listing}")
    writing = [item.nodeid for item in items
               if "small" in _sizes_of(item) and "tmp_path" in getattr(item, "fixturenames", ())]
    if writing:
        raise pytest.UsageError(f"a test that takes tmp_path writes to the disk and is medium: {', '.join(writing)}")
    for item in items:
        if item.get_closest_marker("timeout") is None:
            item.add_marker(pytest.mark.timeout(K_SIZE_TIMEOUTS[_sizes_of(item)[0]]))
