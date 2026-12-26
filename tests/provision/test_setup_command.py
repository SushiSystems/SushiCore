# test_setup_command.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the early exits of provisioning a module, which end before anything is installed."""

from dataclasses import dataclass

import pytest

from sushicore.build_purpose import Purpose, PurposeSwitch
from sushicore.console_memory import RecordingConsole
from sushicore.profile import ModuleProfile
from sushicore.provision import setup_command
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.git_client_memory import InMemoryGitClient
from sushicore.provision.machine_actions import MachineActions
from sushicore.provision.machine_seams import MachineSeams
from sushicore.provision.module_provision import ModuleProvision


from tests.devices.sample_devices import GEFORCE, shared

pytestmark = pytest.mark.medium

K_SWITCH = PurposeSwitch("SX_ANY_MACHINE")


@dataclass
class _PurposeSettings(ProvisionSettings):
    """The settings of a module whose builds can be for any machine."""

    runs_on: str = ""


def _offline_git() -> InMemoryGitClient:
    """Return a git whose clones fail and whose every HEAD is a fixed commit."""
    return InMemoryGitClient(clones=False, default_head="0" * 40)


def test_an_unknown_toolchain_stops_setup_with_the_usage_code(tmp_path, provision_home):
    """Check that an unknown toolchain ends setup with the usage code and an error."""
    console = RecordingConsole()
    profile = ModuleProfile(name="sushidsp", program="sd", env_prefix="SD", root_marker="m")
    (tmp_path / "cli").mkdir()
    (tmp_path / "cli" / "sushistack.deps.toml").write_text('[widget]\ndescription = "w"\n', encoding="utf-8")
    module = ModuleProvision(profile=profile, project_root=lambda: tmp_path,
                             load_config=lambda: ProvisionSettings(platform="linux"),
                             console=lambda: console, git=_offline_git,
                             seams=MachineSeams(toolchains=lambda cfg, gpu: []))
    outcome = setup_command.run_setup(module, dry_run=True, yes=False, toolchains=["nonesuch"])
    assert (outcome.ok, outcome.code) == (False, 2)
    assert [name for name, _ in console.calls if name == "error"]


def _setup(tmp_path, fragment: str, *, warned: str = "", switch: PurposeSwitch | None = None,
           setting: str = "", runs_on: Purpose | None = None) -> tuple[list[str], str]:
    """Run a dry setup of a module that declares *fragment*; return the platforms and the lines."""
    read, console = [], RecordingConsole()

    def devices(platform, warn):
        """Record the platform and answer a machine with one GeForce."""
        read.append(platform)
        if warned:
            warn(warned)
        return shared(GEFORCE)

    (tmp_path / "cli").mkdir()
    (tmp_path / "cli" / "sushistack.deps.toml").write_text(fragment, encoding="utf-8")
    module = ModuleProvision(
        profile=ModuleProfile(name="sushiblas", program="sb", env_prefix="SB", root_marker="m"),
        project_root=lambda: tmp_path,
        load_config=lambda: _PurposeSettings(platform="linux", runs_on=setting),
        console=lambda: console, git=_offline_git,
        seams=MachineSeams(managers=lambda cfg: [], toolchains=lambda cfg, cuda: [],
                           sycl_compiler=lambda cfg, home: (None, "")),
        actions=MachineActions(refresh_path=lambda: None, read_devices=devices,
                               resolve_config=lambda cfg, home=None: {}),
        purpose_switch=switch)
    setup_command.run_setup(module, dry_run=True, yes=False, toolchains=(), runs_on=runs_on)
    return read, "\n".join(str(call.args) for call in console.calls)


K_GPU_PART = '[kernels]\ndescription = "k"\ngpu_only = true\n'


@pytest.mark.parametrize(("fragment", "platforms"), [
    (K_GPU_PART, ["linux"]), ('[widget]\ndescription = "w"\n', []),
], ids=["compiles kernels", "compiles no kernel"])
def test_the_devices_are_read_once_and_only_for_a_module_with_kernels(
        tmp_path, provision_home, fragment, platforms):
    """Check that a module without a kernel asks no driver, and what the others show."""
    read, said = _setup(tmp_path, fragment)
    assert read == platforms
    assert (GEFORCE.name in said) is bool(platforms)


def test_a_choice_that_cannot_be_read_is_said_on_the_console(tmp_path, provision_home):
    """Check that the reader's warning reaches the person."""
    assert "newer version" in _setup(tmp_path, K_GPU_PART, warned="newer version")[1]


@pytest.mark.parametrize(("serves", "asked", "setting", "whole"), [
    (True, Purpose.ANY_MACHINE, "", True), (True, None, "any-machine", True),
    (True, Purpose.THIS_MACHINE, "any-machine", False), (True, None, "", False),
    (False, None, "any-machine", False),
], ids=["asked", "by the setting", "the option wins", "by default", "a module without kernels"])
def test_a_setup_for_any_machine_covers_the_makers_without_a_card_here(
        tmp_path, provision_home, serves, asked, setting, whole):
    """Check that the toolkit of AMD joins that of the GeForce only for such builds."""
    _, said = _setup(tmp_path, K_GPU_PART, switch=K_SWITCH if serves else None, setting=setting, runs_on=asked)
    assert ("gfx1200" in said) is whole
    assert GEFORCE.name in said


def test_a_purpose_nobody_knows_ends_setup_before_anything_is_read(tmp_path, provision_home):
    """Check that a typing mistake in the setting installs nothing."""
    read, said = _setup(tmp_path, K_GPU_PART, switch=K_SWITCH, setting="every-machine")
    assert read == []
    assert "every-machine" in said
