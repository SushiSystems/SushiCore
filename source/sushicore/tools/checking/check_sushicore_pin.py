# check_sushicore_pin.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks that sushicore is required with a lower bound only, and that the settings name that bound.

`K_TOOLING_MINIMUM_VERSION` equals the bound in `cli/pyproject.toml`, or in the root file where there
is no `cli/`. The release `.github/constraints.txt` fixes for CI is below the bound of neither file.

Usage: python -m sushicore.tools.checking.check_sushicore_pin [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402

K_CLI_FOLDER = Path("cli")
K_PROJECT_FILES = (K_CLI_FOLDER / "pyproject.toml", Path("pyproject.toml"))
K_SETTINGS_FILE = Path("tools") / "settings.py"
K_MINIMUM_NAME = "K_TOOLING_MINIMUM_VERSION"
K_REQUIREMENT = re.compile(r"^\s*sushicore(?![A-Za-z0-9_.-])\s*(?:\[[^\]]*\])?\s*(?P<spec>[^;]*)",
                           re.IGNORECASE)
K_UPPER = re.compile(r"(<|<=|==|~=|===)\s*[0-9]")
K_LOWER = re.compile(r">=\s*(?P<version>[0-9][0-9A-Za-z._-]*)")
K_RELEASE = re.compile(r"[0-9]+(?:\.[0-9]+)*")
K_PRERELEASE = re.compile(r"[0-9][._-]?(?:a|b|c|rc|alpha|beta|pre|preview|dev)[0-9]*", re.IGNORECASE)
K_CONSTRAINTS_FILE = Path(".github") / "constraints.txt"
K_CONSTRAINT = re.compile(r"^\s*sushicore\s*==\s*(?P<version>[0-9][0-9A-Za-z._-]*)",
                          re.MULTILINE | re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ProjectFile:
    """Holds one pyproject.toml, the dependency strings it declares and what the settings say of it.

    *pins* is true for the file whose sushicore bound the settings must name, and *minimum* is the
    value `K_TOOLING_MINIMUM_VERSION` has in the repository's settings, or None when they set none.
    *installed* is the release CI installs by the constraints file, or None when it fixes none.
    """

    path: Path
    dependencies: tuple[str, ...]
    pins: bool = False
    minimum: str | None = None
    installed: str | None = None


def _read(path: Path, pins: bool, minimum: str | None, installed: str | None) -> ProjectFile | None:
    """Returns the project file at *path* with its dependencies, or None when it is not one."""
    if not path.is_file():
        return None
    try:
        project = tomllib.loads(path.read_text(encoding="utf-8")).get("project", {})
    except tomllib.TOMLDecodeError:
        return None
    dependencies = project.get("dependencies", [])
    declared = tuple(item for item in dependencies if isinstance(item, str))
    return ProjectFile(path, declared, pins, minimum, installed)


def settings_minimum(text: str) -> str | None:
    """Returns the string a settings text assigns to `K_TOOLING_MINIMUM_VERSION`, or None."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
                and any(isinstance(target, ast.Name) and target.id == K_MINIMUM_NAME for target in node.targets)):
            return node.value.value
    return None


def ci_release(root: Path) -> str | None:
    """Returns the sushicore release the constraints file of *root* fixes for CI, or None."""
    constraints = root / K_CONSTRAINTS_FILE
    match = K_CONSTRAINT.search(constraints.read_text(encoding="utf-8")) if constraints.is_file() else None
    return match.group("version") if match is not None else None


def pin_file(root: Path) -> Path:
    """Returns the project file whose sushicore bound the settings of *root* must name."""
    return root / K_PROJECT_FILES[0] if (root / K_CLI_FOLDER).is_dir() else root / K_PROJECT_FILES[1]


def collect(paths: list[Path]) -> Iterable[ProjectFile]:
    """Returns the project files of each repository root given."""
    roots = [path if path.is_dir() else path.parent for path in paths]
    found: list[ProjectFile] = []
    for root in roots:
        settings = root / K_SETTINGS_FILE
        minimum = settings_minimum(settings.read_text(encoding="utf-8")) if settings.is_file() else None
        pinned, installed = pin_file(root), ci_release(root)
        found += [project for name in K_PROJECT_FILES
                  if (project := _read(root / name, root / name == pinned, minimum, installed)) is not None]
    return found


def _version(text: str) -> tuple[int | str, ...]:
    """Returns *text* as a version to compare, numbers as numbers and trailing zeros dropped."""
    parts: list[int | str] = [int(part) if part.isdigit() else part for part in text.split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def _order(text: str) -> tuple[tuple[int, ...], bool]:
    """Returns what version *text* is ordered by: its release numbers, then whether it is a final one."""
    numbers = K_RELEASE.match(text)
    parts = [int(part) for part in numbers.group().split(".")] if numbers else []
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts), K_PRERELEASE.search(text) is None


def rule_no_upper_bound(project: ProjectFile) -> Iterator[Issue]:
    """Yields an issue when the sushicore requirement caps or fixes the version."""
    for dependency in project.dependencies:
        match = K_REQUIREMENT.match(dependency)
        if match is not None and K_UPPER.search(match.group("spec")):
            yield Issue(project.path, 1, f"'{dependency}' bounds sushicore from above; keep the lower bound only")


def _lower_bounds(project: ProjectFile) -> Iterator[tuple[str, str]]:
    """Yields each sushicore requirement of *project* that has a lower bound, with that bound."""
    for dependency in project.dependencies:
        match = K_REQUIREMENT.match(dependency)
        lower = K_LOWER.search(match.group("spec")) if match is not None else None
        if lower is not None:
            yield dependency, lower.group("version")


def rule_minimum_is_the_pin(project: ProjectFile) -> Iterator[Issue]:
    """Yields an issue when `K_TOOLING_MINIMUM_VERSION` differs from the lower bound the pin file sets."""
    if not project.pins or project.minimum is None:
        return
    for dependency, bound in _lower_bounds(project):
        if _version(bound) != _version(project.minimum):
            yield Issue(project.path, 1,
                        f"{K_MINIMUM_NAME} is '{project.minimum}' but '{dependency}' requires "
                        f"{bound}; set one value in both")


def rule_ci_installs_the_bound(project: ProjectFile) -> Iterator[Issue]:
    """Yields an issue when the release the constraints file fixes for CI is below the lower bound."""
    if project.installed is None:
        return
    for dependency, bound in _lower_bounds(project):
        if _order(project.installed) < _order(bound):
            yield Issue(project.path, 1,
                        f"'{dependency}' cannot be installed with sushicore=={project.installed} of "
                        f"{K_CONSTRAINTS_FILE.as_posix()}; raise that one")


K_CHECKER = Checker(
    description="Checks that sushicore is required with a lower bound only, and that the settings name it.",
    collect=collect,
    rules={"rule_no_upper_bound": rule_no_upper_bound, "rule_minimum_is_the_pin": rule_minimum_is_the_pin,
           "rule_ci_installs_the_bound": rule_ci_installs_the_bound},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
