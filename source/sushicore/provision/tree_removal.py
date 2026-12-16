# tree_removal.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Deletes a directory tree, the read-only files git leaves in a clone included."""

from __future__ import annotations

import logging
import os
import shutil
import stat
import sys
from pathlib import Path
from typing import Callable

from .links import is_dir_link, remove_dir_link

_log = logging.getLogger(__name__)


def remove_tree(path: Path) -> None:
    """Delete *path* whatever it is: a link alone, or a tree with its read-only files."""
    if is_dir_link(path):
        remove_dir_link(path)
    elif path.is_dir():
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=_clear_read_only)
        else:
            shutil.rmtree(path, onerror=_clear_read_only)
    elif path.exists():
        path.unlink()


def discard_tree(path: Path) -> bool:
    """Delete *path* as :func:`remove_tree` does and report whether that succeeded.

    For a caller that is already ending in its own error: a deletion that fails is logged
    and does not replace that error.
    """
    try:
        remove_tree(path)
    except OSError as error:
        _log.warning("could not remove %s: %s", path, error)
        return False
    return True


def _clear_read_only(function: Callable[[str], None], path: str, _error: object) -> None:
    """Make *path* writable and repeat the removal that failed on it."""
    os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    function(path)
