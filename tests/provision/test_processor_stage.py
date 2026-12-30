# test_processor_stage.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests when an install run downloads the driver of the processor."""

from __future__ import annotations

import pytest

from sushicore.devices import DeviceLevel, DeviceSelection, SelectedDevice
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.dependency_home import DependencyHome
from sushicore.provision.download_verifier import DownloadVerifier
from sushicore.provision.fragments_memory import InMemoryDependencySource
from sushicore.provision.install_context import InstallContext
from sushicore.provision.licence_consent import LicenceConsent
from sushicore.provision.processor_driver import find_processor_driver
from sushicore.provision.processor_stage import K_DRIVER_LICENCES, ProcessorStage
from sushicore.provision.toolchain_selection import ToolchainSelection

from tests.devices.sample_devices import PROCESSOR, shared

from .processor_fakes import K_RYZEN, WheelIndex, unpacked

pytestmark = pytest.mark.medium

K_OFF = DeviceSelection((SelectedDevice(PROCESSOR, DeviceLevel.OFF),))


def _context(home, console, index, **overrides) -> InstallContext:
    """Return a Windows run below *home* that accepted the licences of the driver."""
    consent = LicenceConsent(console, accept_flag=True)
    consent.request(K_DRIVER_LICENCES)
    source = index.source()
    return InstallContext(**{
        "cfg": ProvisionSettings(platform="windows"), "home": DependencyHome(lambda: home),
        "consent": consent, "devices": shared(PROCESSOR),
        "verifier": DownloadVerifier(source.digests("windows"), source.downloads("windows")),
        **overrides})


def _stage(index, console, processors=()) -> ProcessorStage:
    """Return the stage of a machine whose own drivers run on *processors*."""
    return ProcessorStage(index.source(), console, read_processors=lambda: processors,
                          fetch=index.fetch)


def test_a_processor_without_a_driver_gets_one(tmp_path, recording_console):
    """Names the licences and the size first, and wants nothing on the next run."""
    index = WheelIndex()
    ctx, stage = _context(tmp_path, recording_console, index), _stage(index, recording_console)

    asked, rows = stage.licences(ctx), stage.rows(ctx)
    stage.provision(ctx)

    assert asked == list(K_DRIVER_LICENCES)
    assert [row[:3] for row in rows] == [
        (name, "MISSING", "sushiruntime") for name in index.fetched]
    assert "about 120 MB from PyPI" in rows[0][3]
    assert find_processor_driver("windows", ctx.home) is not None
    assert (stage.licences(ctx), stage.rows(ctx)[0][1], ctx.warnings) == ([], "OK", [])


@pytest.mark.parametrize(("processors", "overrides", "status"), [
    ((K_RYZEN,), {}, "OK"),
    ((), {"devices": K_OFF}, "NOT NEEDED"),
    ((), {"selection": ToolchainSelection(frozenset({"oneapi"}))}, "MISSING"),
    ((), {"selection": ToolchainSelection(opencl_processor=False)}, "NOT NEEDED"),
    ((), {"dry_run": True}, "MISSING"),
], ids=["a driver of the machine", "the processor is off", "oneAPI brings one",
        "the toolchain needs none", "a dry run"])
def test_nothing_is_fetched_where_none_is_needed(
        tmp_path, recording_console, processors, overrides, status):
    """Leaves the machine as it is."""
    index = WheelIndex()
    ctx = _context(tmp_path, recording_console, index, **overrides)
    stage = _stage(index, recording_console, processors)

    rows = stage.rows(ctx)
    stage.provision(ctx)

    assert (index.fetched, rows[0][1], ctx.warnings) == ([], status, [])


def test_a_module_that_pins_no_driver_has_no_part_in_it(tmp_path, recording_console):
    """Does not ask the machine for a module without kernels."""
    index, asked = WheelIndex(), []
    stage = ProcessorStage(InMemoryDependencySource([]), recording_console,
                           read_processors=lambda: asked.append(1) or (), fetch=index.fetch)
    ctx = _context(tmp_path, recording_console, index)

    stage.provision(ctx)

    assert (stage.rows(ctx), stage.licences(ctx), index.fetched, asked) == ([], [], [], [])


def test_a_run_without_consent_fetches_nothing_and_warns(tmp_path, recording_console):
    """Names both licences in the warning."""
    index = WheelIndex()
    ctx = _context(tmp_path, recording_console, index, consent=None)

    _stage(index, recording_console).provision(ctx)

    assert index.fetched == []
    assert [all(licence.link in warning for licence in K_DRIVER_LICENCES)
            for warning in ctx.warnings] == [True]


def test_a_failed_download_warns_and_the_run_goes_on(tmp_path, recording_console):
    """Leaves the processor as it was."""
    def offline(url, target):
        """Fail as an unreachable host does."""
        raise OSError("no route to host")

    index = WheelIndex()
    ctx = _context(tmp_path, recording_console, index)
    ProcessorStage(index.source(), recording_console, read_processors=lambda: (),
                   fetch=offline).provision(ctx)

    assert ["no route to host" in warning for warning in ctx.warnings] == [True]


def test_a_driver_fetched_before_gets_its_settings_again(tmp_path, recording_console):
    """Lets a dependency root that moved work after the next setup."""
    index = WheelIndex()
    root = unpacked(tmp_path, "intelocl64.dll", "tbb12.dll")

    _stage(index, recording_console).provision(_context(tmp_path, recording_console, index))

    assert (root / "cl.cfg").read_text(encoding="utf-8") == f"CL_CONFIG_TBB_DLL_PATH = {root}\n"
    assert index.fetched == []
