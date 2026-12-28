# test_python_packages.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests how the packages and the imports of a Python repository are read."""

from __future__ import annotations

import pytest

from sushicore.map.model import Include, ModuleKind
from sushicore.map.python_packages import PythonPackages


pytestmark = pytest.mark.small


K_PATHS = ("source/app/__init__.py", "source/app/__main__.py", "source/app/core/__init__.py",
           "source/app/core/model.py", "source/app/view.py",
           "tests/__init__.py", "tests/test_view.py")


def test_modules_are_the_folders_with_a_package_file():
    """Makes a module of each package, one of tests and one with a program among them."""
    modules = PythonPackages(K_PATHS).modules()
    kinds = {folder: (module.kind, module.has_program) for folder, module in modules.items()}
    assert kinds == {"source/app": (ModuleKind.LIBRARY, True),
                     "source/app/core": (ModuleKind.LIBRARY, False),
                     "tests": (ModuleKind.TEST, False)}


@pytest.mark.parametrize(("line", "target"), [
    ("from .core.model import Model", "source/app/core/model.py"),
    ("from .core import model", "source/app/core/model.py"),
    ("from .core import Model", "source/app/core/__init__.py"),
    ("from . import core as c", "source/app/core/__init__.py"),
    ("import app.core.model", "source/app/core/model.py"),
    ("from app.core import (\n    model,  # the data\n)", "source/app/core/model.py"),
])
def test_imports_of_finds_the_file_a_name_stands_for(line, target):
    """Resolves relative and absolute imports to a module file before a package."""
    found = PythonPackages(K_PATHS).imports_of("source/app/view.py", f"import os\n{line}\n")
    assert found == [Include("source/app/view.py", target, 2)]


def test_imports_of_leaves_out_an_import_inside_a_function():
    """Reads only what is imported when the file is loaded."""
    text = "def f():\n    from .core import model\n"
    assert PythonPackages(K_PATHS).imports_of("source/app/view.py", text) == []
