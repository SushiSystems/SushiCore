# test_module_provision.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for what a module hands the shared commands."""

from types import SimpleNamespace

import pytest

from sushicore.build_purpose import Purpose, PurposeSwitch
from sushicore.errors import ConfigError
from sushicore.profile import ModuleProfile
from sushicore.provision import module_plan
from sushicore.provision.module_provision import ModuleProvision

from .sushi_fakes import write_fragment


@pytest.mark.medium
def test_a_library_no_locator_and_no_sibling_provides_is_reported_missing(
        tmp_path, provision_home):
    """Check that a module that names no locator reports a pinned library nothing else provides."""
    root = tmp_path / "dsp"
    write_fragment(root, {"sushilog": "v1.0.0"})
    profile = ModuleProfile(name="sushidsp", program="sd", env_prefix="SD", root_marker="m")
    module = ModuleProvision(profile=profile, project_root=lambda: root, load_config=lambda: None,
                             console=lambda: None)

    assert module_plan.closure_for(module, root).missing == (("sushilog", "sushidsp"),)


def _provision(switch: PurposeSwitch | None) -> ModuleProvision:
    """Return a module with *switch*."""
    return ModuleProvision(
        profile=ModuleProfile(name="sushix", program="sx", env_prefix="SX", root_marker="m"),
        project_root=lambda: None, load_config=lambda: None, purpose_switch=switch)


@pytest.mark.small
@pytest.mark.parametrize(("command", "setting", "asked", "expected"), [
    ("ship", "", None, Purpose.ANY_MACHINE),
    ("setup", "", None, Purpose.THIS_MACHINE),
    ("ship", "this-machine", None, Purpose.THIS_MACHINE),
    ("setup", "this-machine", Purpose.ANY_MACHINE, Purpose.ANY_MACHINE),
])
def test_the_purpose_follows_the_command_the_settings_and_the_option(
        command, setting, asked, expected):
    """Check the order for a command that gives a build away and for one that does not."""
    module = _provision(PurposeSwitch("SX_ANY_MACHINE"))
    assert module.purpose(command, SimpleNamespace(runs_on=setting), asked) is expected


@pytest.mark.small
def test_a_project_without_a_switch_is_built_for_this_machine():
    """Check that settings which carry no purpose are not asked for one."""
    assert _provision(None).purpose("package", SimpleNamespace(), None) is Purpose.THIS_MACHINE


@pytest.mark.small
def test_a_setting_that_names_no_purpose_stops_the_command():
    """Check that a typing mistake is an error."""
    with pytest.raises(ConfigError):
        _provision(PurposeSwitch("SX_ANY_MACHINE")).purpose(
            "ship", SimpleNamespace(runs_on="elsewhere"), None)
