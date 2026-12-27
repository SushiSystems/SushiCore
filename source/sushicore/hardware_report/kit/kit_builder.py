# kit_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Puts a suite, its libraries and the collector into one archive."""

from __future__ import annotations

import dataclasses
import os
import zipfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path, PurePosixPath
from typing import final

from ..collect.kit_main import K_KIT_SUITE
from ..collect.suite import BenchSuite, suite_to_json
from ..errors import KitError
from .library_finder import LibraryFinder, current_finder

#: The folder of a kit that holds the programs and their libraries.
K_PROGRAM_FOLDER = "bin"
#: What of this package a kit carries: the collector and what it imports, all standard library.
K_COLLECTOR_PARTS = ("errors.py", "error_mode_api.py", "hardware_report/errors.py",
                     "hardware_report/record", "hardware_report/collect")
#: Packages whose own `__init__.py` imports more than a kit carries; a kit gets an empty one.
K_BARE_PACKAGES = ("sushicore", "sushicore/hardware_report")
K_START_SCRIPT = "collect.py"
K_START_TEXT = '''"""Runs the benchmarks of this folder on every device and writes one report file."""

import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("This needs Python 3.11 or later; https://www.python.org/downloads/ has it.")

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sushicore.hardware_report.collect.kit_main import main  # noqa: E402

sys.exit(main(Path(__file__).resolve().parent))
'''
K_README_TEXT = """{project} {version} benchmark kit
{rule}

This folder measures what the processors of a machine can do and how fast {project} runs on them.

1. Install the current driver of your graphics card, and Python 3.11 or later.
2. Close games, video and other heavy programs. Put a laptop on its charger.
3. In this folder, run:

       python collect.py

   On Linux the command is `python3 collect.py`, and your user has to be in the groups `render` and
   `video` for a program to reach an AMD or Intel graphics card.
   Every program runs on every device, which can take an hour. The screen may stutter.
4. Send back the file it names at the end, <name>.hwreport.json.

The file holds the processor, the memory, the graphics cards, their drivers and the measured times.
The collector asks for no name and no serial number, and it cuts your user name, the computer's
name and your home folder out of what the programs print. A label you give is kept as you type it.
Nothing is sent anywhere: open the file in a text editor and read it before you send it.

A stopped run keeps every finished program in its file. `python collect.py --help` lists the
options, such as --only to run one program again.
"""


@final
class KitBuilder:
    """Builds the archive a person unpacks and runs with Python alone."""

    def __init__(self, suite: BenchSuite, plugins: Sequence[Path] = (),
                 notices: Mapping[str, Path] | None = None,
                 finder: LibraryFinder | None = None) -> None:
        """Keeps what goes into the kit.

        Args:
            suite: The programs, where they are built.
            plugins: Libraries the programs load by name while they run, so no import table has them.
            notices: The licence and notice files, each by its path below the kit's folder.
            finder: Finds the libraries the programs start with; the running system's by default.
        """
        self._suite = suite
        self._plugins = tuple(plugins)
        self._notices = dict(notices or {})
        self._finder = finder or current_finder()

    def build(self, archive: Path, say: Callable[[str], None] = lambda line: None) -> Path:
        """Writes the kit to *archive* and returns that path.

        Raises:
            KitError: A program of the suite is not built, or a library it needs is not found.
        """
        suite = self._suite
        programs = [suite.root / path for path in self._paths()]
        for program in programs:
            if not program.is_file():
                raise KitError(f"{program} is not built")
        libraries = self._finder.find([*programs, *self._plugins], suite.environment)
        folder = archive.name.removesuffix(".zip")
        archive.parent.mkdir(parents=True, exist_ok=True)
        draft = archive.with_name(archive.name + ".part")
        with zipfile.ZipFile(draft, "w", zipfile.ZIP_DEFLATED) as kit:
            for file in _unique([*programs, *self._plugins, *libraries]):
                say(f"  {file.name}")
                kit.write(file, f"{folder}/{K_PROGRAM_FOLDER}/{file.name}")
            for name, file in self._notices.items():
                kit.write(file, f"{folder}/{name}")
            for name, text in self._texts():
                kit.writestr(f"{folder}/{name}", text)
        draft.replace(archive)
        return archive

    def _paths(self) -> list[PurePosixPath]:
        """Returns the path of each program below the suite's root, each once."""
        paths = [self._suite.device_program.path, *(p.path for p in self._suite.programs)]
        return list(dict.fromkeys(paths))

    def _texts(self) -> Iterable[tuple[str, str]]:
        """Yields the text files of the kit by their path in it."""
        suite = self._suite
        moved = dataclasses.replace(
            suite,
            device_program=dataclasses.replace(
                suite.device_program, path=_packed(suite.device_program.path)),
            programs=tuple(dataclasses.replace(p, path=_packed(p.path)) for p in suite.programs))
        yield K_KIT_SUITE, suite_to_json(moved, K_PROGRAM_FOLDER)
        yield K_START_SCRIPT, K_START_TEXT
        heading = f"{suite.identity.project} {suite.identity.version} benchmark kit"
        yield "README.txt", K_README_TEXT.format(
            project=suite.identity.project, version=suite.identity.version, rule="=" * len(heading))
        for package in K_BARE_PACKAGES:
            yield f"{package}/__init__.py", ""
        source = resources.files("sushicore")
        for part in K_COLLECTOR_PARTS:
            yield from _sources(source.joinpath(*part.split("/")), f"sushicore/{part}")


def _packed(path: PurePosixPath) -> PurePosixPath:
    """Returns where the program at *path* is in a kit."""
    return PurePosixPath(K_PROGRAM_FOLDER) / path.name


def _sources(part: Traversable, name: str) -> Iterable[tuple[str, str]]:
    """Yields the Python files of a file or a folder by their path in the kit."""
    if part.is_file():
        yield name, part.read_text(encoding="utf-8")
        return
    for child in sorted(part.iterdir(), key=lambda item: item.name):
        if child.is_dir() and child.name != "__pycache__" or child.name.endswith(".py"):
            yield from _sources(child, f"{name}/{child.name}")


def _unique(files: Iterable[Path]) -> list[Path]:
    """Returns *files* without a second one of the same name, since a kit has one folder for them."""
    kept: dict[str, Path] = {}
    for file in files:
        kept.setdefault(file.name.lower() if os.name == "nt" else file.name, file)
    return list(kept.values())
