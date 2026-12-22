# test_check_package_layers.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the decisions of tools/layering/check_package_layers.py on layer tables and parsed source."""

from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path, PurePosixPath

import pytest

K_TEST_SIZE = "small"


from sushicore.tools.layering.check_package_layers import (  # noqa: E402
    K_CHECKER,
    K_COMPONENTS,
    K_LAYERED,
    Repository,
    Source,
    _component_problems,
    _forbidden_names,
    _import_problems,
    _unlayered_keys,
    _upward_imports,
    collect,
)

K_PACKAGES = {package.name: package for package in K_LAYERED}
K_PROVISION = K_PACKAGES["sushicore.provision"]
K_DOCS_BUNDLE = K_PACKAGES["sushicore.docs_bundle"]

K_COMPONENT = """from dataclasses import dataclass
from typing import final

from rich.text import Text

from ..theme import Theme


@final
@dataclass(frozen=True, slots=True)
class Title:
    text: str

    def render(self, theme: Theme) -> Text:
        return Text(self.text)
"""


def _problems(stem: str, text: str) -> list[str]:
    """Returns every problem a ui file named *stem* holding *text* has, shape first, then imports."""
    tree = ast.parse(text)
    return [problem for _, problem in [*_component_problems(stem, tree), *_import_problems(tree)]]


def test_reports_a_module_without_a_layer():
    assert list(_unlayered_keys(K_PROVISION, ["home", "brand_new", ""])) == ["brand_new"]


def test_reports_every_form_of_an_upward_import():
    home = ast.parse("from . import steps\nfrom sushicore.provision import commands\n")
    cuda = ast.parse("def later():\n    from .. import steps\n")
    found = [*_upward_imports(K_PROVISION, "home", [], home), *_upward_imports(K_PROVISION, "gpu.cuda", ["gpu"], cuda)]
    assert found == [(1, "steps"), (2, "commands"), (2, "steps")]


@pytest.mark.parametrize(
    ("package", "own", "text", "expected"),
    [
        (K_PROVISION, "config", "from . import home\n", []),
        (K_DOCS_BUNDLE, "page_text", "from .publish_list import read\n", [(1, "publish_list")]),
    ],
    ids=["provision allows it", "docs_bundle does not"],
)
def test_a_sideways_import_passes_only_where_the_package_allows_it(package, own, text, expected):
    assert list(_upward_imports(package, own, [], ast.parse(text))) == expected


@pytest.mark.parametrize(
    ("package", "text", "expected"),
    [
        (K_DOCS_BUNDLE, "import typer\n\ndef run():\n    import click\n", [(1, "typer")]),
        (K_PROVISION, "def run():\n    import sushihub.cli\n", [(2, "sushihub.cli")]),
    ],
    ids=["module level only", "nested too"],
)
def test_reports_a_forbidden_import_at_module_level_only_where_asked(package, text, expected):
    assert list(_forbidden_names(package, ast.parse(text))) == expected


def test_accepts_a_component_of_the_right_shape():
    assert _problems("title", K_COMPONENT) == []


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("@final\n", "", "Title is not marked final"),
        ("slots=True", "slots=False", "Title is not a frozen dataclass with slots"),
        ("self, theme: Theme", "self, theme: Theme, width: int", "Title.render does not take exactly self and theme"),
        ("from ..theme import Theme", "from ..theme import Theme\nfrom ..console import Console",
         "a component may not import sushicore.console"),
    ],
    ids=["not final", "not a frozen slots dataclass", "a wrong render signature", "a forbidden import"],
)
def test_reports_each_way_a_component_breaks_its_shape(old, new, problem):
    assert _problems("title", K_COMPONENT.replace(old, new)) == [problem]


def test_reports_a_file_whose_class_is_not_named_after_it():
    assert _problems("header", K_COMPONENT) == ["defines ['Title'], not the one public class Header"]


def _found(rule: str, package: str, relative: str, text: str) -> list[tuple[str, int, str]]:
    """Returns what a rule says about one file of a package, as its path, line and message."""
    source = Source(Path(relative), PurePosixPath(relative), ast.parse(text))
    issues = K_CHECKER.rules[rule](Repository({package: (source,)}))
    return [(issue.path.as_posix(), issue.line, issue.message) for issue in issues]


@pytest.mark.parametrize(
    ("rule", "package", "relative", "text", "expected"),
    [
        ("rule_unlayered_module", "sushicore.provision", "brand_new.py", "",
         [("brand_new.py", 1, "brand_new has no layer in the sushicore.provision table")]),
        ("rule_unlayered_module", "sushicore.provision", "__init__.py", "", []),
        ("rule_upward_import", "sushicore.provision", "home.py", "from . import steps\n",
         [("home.py", 1, "home imports steps, which is not in a lower layer")]),
        ("rule_upward_import", "sushicore.provision", "gpu/cuda.py", "from .. import steps\n",
         [("gpu/cuda.py", 1, "gpu.cuda imports steps, which is not in a lower layer")]),
        ("rule_upward_import", "sushicore.provision", "brand_new.py", "from . import steps\n", []),
        ("rule_upward_import", "sushicore.provision", "gpu/windows_installer.py", "from . import cuda\n",
         [("gpu/windows_installer.py", 1, f"gpu.windows_installer imports {name}, which is not in a lower layer")
          for name in ("gpu", "gpu.cuda")]),
        ("rule_ui_component", K_COMPONENTS, "title.py", K_COMPONENT, []),
        ("rule_ui_component", K_COMPONENTS, "header.py", K_COMPONENT,
         [("header.py", 1, "defines ['Title'], not the one public class Header")]),
        ("rule_ui_component", K_COMPONENTS, "__init__.py", "class Anything:\n    pass\n", []),
    ],
    ids=["unlayered", "the package itself", "upward", "upward from a sub-folder", "no layer to judge",
         "upward beside the file",
         "a component", "a component under another name", "an exempt file"],
)
def test_each_rule_judges_the_files_it_is_given(rule, package, relative, text, expected):
    assert _found(rule, package, relative, text) == expected


def test_a_forbidden_import_is_named_with_its_package():
    package = next(p for p in K_LAYERED if p.forbidden)
    name = sorted(package.forbidden)[0]
    assert _found("rule_forbidden_import", package.name, "a.py", f"import {name}\n") == [
        ("a.py", 1, f"{package.name} may not import {name}")]


class ShellTest(unittest.TestCase):
    """Covers what the shell reads from a tree on disk."""

    K_TEST_SIZE = "medium"

    def test_collect_reads_layered_packages_at_any_depth_and_components_one_deep(self) -> None:
        components = "source/" + K_COMPONENTS.replace(".", "/")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("source/sushicore/provision/gpu/cuda.py", "source/sushicore/provision/notes.txt",
                         f"{components}/title.py", f"{components}/deep/other.py"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text("", encoding="utf-8")
            repository = collect([root, root / "missing"])[0]
        self.assertEqual([s.relative.as_posix() for s in repository.packages["sushicore.provision"]
                          if s.relative.as_posix().endswith("cuda.py")], ["gpu/cuda.py"])
        self.assertEqual([s.path.name for s in repository.packages[K_COMPONENTS]], ["title.py"])
        self.assertEqual(repository.packages["sushicore.docs_bundle"], ())
