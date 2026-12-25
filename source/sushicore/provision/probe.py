# probe.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks that a binary of this machine runs.

The GPU vendor and Visual Studio finders are re-exported for the module CLIs that import them here.
"""

from __future__ import annotations

import logging

from sushicore.proc import CommandRunner, did_not_run
from sushicore.provision.gpu_vendor import classify_display_adapters, detect_gpu_vendor  # noqa: F401
from sushicore.moved_name import moved_attribute
from sushicore.provision.vs_locator import find_vcvars  # noqa: F401
from sushicore.quiet_runner import quiet_runner

_log = logging.getLogger(__name__)


def binary_works(cmd: str, runner: CommandRunner | None = None) -> bool:
    """Return True only if *cmd* is on PATH (or an absolute path) and runs cleanly.

    Tries --version first; falls back to -version for tools that use that flag.
    A missing binary, a crash, or a non-zero exit all return False.

    Args:
        runner: Runs the command; the quiet runner when ``None``.
    """
    run = runner or quiet_runner()
    for flag in ("--version", "-version"):
        code, _out, err = run.capture([cmd, flag], timeout=15)
        if did_not_run(cmd, code, err):
            _log.debug("%s did not run (%s); it is reported as not working", cmd, err)
            return False
        if code == 0:
            return True
    return False


#: Each name that left this module and the module that holds it now.
K_MOVED = {
    "K_RC_GLOBS": "sushicore.provision.glob_search",
    "active_sycl_compiler": "sushicore.provision.toolchain_status",
    "first_existing": "sushicore.provision.glob_search",
    "installed_toolchain": "sushicore.provision.home",
    "is_integrated_adapter": "sushicore.provision.gpu_vendor",
    "resolve_local_config": "sushicore.provision.local_config",
    "toolchain_presence": "sushicore.provision.toolchain_status",
    "toolchain_status": "sushicore.provision.toolchain_status",
}


def __getattr__(name: str) -> object:
    """Return a name that moved to another module, with a deprecation warning."""
    return moved_attribute(globals(), K_MOVED, name)
