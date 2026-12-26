# test_chosen_toolkit_locator.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Any vendor's toolkit is chosen, installed, remembered and named in its root variable."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from sushicore.provision.gpu.chosen_toolkit_locator import ChosenToolkitLocator
from sushicore.provision.gpu.toolkit_choice import ToolkitChoice
from sushicore.provision.gpu.toolkit_choice_file import ToolkitChoiceFile
from sushicore.provision.gpu.toolkit_vendor_memory import FixedHardware, InMemoryToolkitVendor
from sushicore.provision.user_environment import ProfileEnvironment

pytestmark = pytest.mark.medium

K_CFG = SimpleNamespace(platform="linux")
K_ROOT_VARIABLE = "FAKE_TOOLKIT_PATH"
K_OVERRIDE = "FAKE_TOOLKIT_RELEASE"
K_LABELS = {"new": "2.0", "old": "1.0"}


def _scene(tmp_path: Path, recording_console, *, hardware="new", **vendor_options):
    """Return a locator over an in-memory vendor, a profile file and a choice file under *tmp_path*."""
    vendor = InMemoryToolkitVendor(
        tmp_path / "toolkits", labels=K_LABELS, published=("1.0", "2.0"),
        hardware=None if hardware is None else FixedHardware(hardware), **vendor_options)
    choices = ToolkitChoiceFile(tmp_path / "choice.json")
    user = ProfileEnvironment(tmp_path / "profile")
    process: dict[str, str] = {}
    return SimpleNamespace(
        vendor=vendor, choices=choices, user=user, process=process, console=recording_console,
        locator=ChosenToolkitLocator(vendor, choices, user, process))


@pytest.fixture
def parts(tmp_path, recording_console):
    """Return a scene whose cards are named ``new`` and fit release 2.0."""
    return _scene(tmp_path, recording_console)


def test_provision_installs_the_release_the_hardware_needs(parts):
    """Check that the release chosen for the cards is the one installed."""
    assert parts.locator.provision(K_CFG, dry_run=False, console=parts.console) is True

    assert parts.vendor.installed == ["2.0"]


def test_provision_names_the_root_in_the_process_variable(parts):
    """Check that the process variable holds the root of the installed release."""
    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.process[K_ROOT_VARIABLE] == str(parts.vendor.root_of("2.0"))


def test_provision_names_the_root_in_the_user_variable(parts):
    """Check that the user's persistent variable holds the root of the installed release."""
    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.user.read(K_ROOT_VARIABLE) == str(parts.vendor.root_of("2.0"))


def test_locate_finds_the_toolkit_that_provision_named(parts):
    """Check that locate returns the root provision wrote to the process variable."""
    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.locator.locate(K_CFG).root == parts.vendor.root_of("2.0")


def test_provision_records_the_choice(parts):
    """Check that the choice file holds the fingerprint, the platform and the release."""
    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.choices.read() == ToolkitChoice("new", "linux-x86_64", "2.0")


def test_a_recorded_choice_is_reused_without_the_network(parts):
    """Check that the same hardware reuses its release with the index unreachable."""
    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)
    parts.vendor.offline = True

    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.vendor.chosen == ["new"]
    assert parts.console.texts("warn") == []


def test_new_hardware_chooses_again(parts):
    """Check that a changed fingerprint is not served the recorded release."""
    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)
    parts.vendor.hardware = FixedHardware("old")

    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.vendor.installed == ["2.0", "1.0"]


def test_the_override_installs_its_release(parts):
    """Check that the release the override variable names is the one installed."""
    parts.process[K_OVERRIDE] = "1.0"

    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.vendor.installed == ["1.0"]


def test_the_override_is_not_recorded(parts):
    """Check that an override leaves the choice file without a record."""
    parts.process[K_OVERRIDE] = "1.0"

    parts.locator.provision(K_CFG, dry_run=False, console=parts.console)

    assert parts.choices.read() is None


def test_an_unknown_override_installs_nothing_and_says_why(parts):
    """Check that an override no release matches fails the provision with its reason."""
    parts.process[K_OVERRIDE] = "9.9"

    assert parts.locator.provision(K_CFG, dry_run=False, console=parts.console) is False

    assert parts.vendor.installed == []
    assert parts.console.texts("warn") == [
        "Fake toolkit not installed: no release 9.9; the build uses the CPU path."]


def test_an_unreachable_index_keeps_the_toolkit_in_use(tmp_path, recording_console):
    """Check that an offline run that needs another toolkit names the one that stays in use."""
    existing = Path("system-toolkit")
    parts = _scene(tmp_path, recording_console, toolkit_roots=[existing], unfit_roots=[existing])
    parts.process[K_ROOT_VARIABLE] = str(existing)
    parts.vendor.offline = True

    assert parts.locator.provision(K_CFG, dry_run=False, console=parts.console) is False

    assert parts.vendor.installed == []
    assert parts.console.texts("warn") == [
        f"Fake toolkit not installed: offline; the toolkit at {existing} stays in use."]


def test_no_driver_installs_nothing_and_says_so(tmp_path, recording_console):
    """Check that a machine without the vendor's driver is reported and left alone."""
    parts = _scene(tmp_path, recording_console, hardware=None)

    assert parts.locator.provision(K_CFG, dry_run=False, console=parts.console) is False

    assert parts.vendor.installed == []
    assert parts.console.texts("warn") == [
        "The driver reported no card; the Fake toolkit is not installed and the build "
        "uses the CPU path."]


def test_dry_run_installs_nothing(parts):
    """Check that a dry run installs no release."""
    parts.locator.provision(K_CFG, dry_run=True, console=parts.console)

    assert parts.vendor.installed == []


def test_dry_run_does_not_write_the_root_variable(parts):
    """Check that a dry run leaves the process variable unset."""
    parts.locator.provision(K_CFG, dry_run=True, console=parts.console)

    assert K_ROOT_VARIABLE not in parts.process


def test_hardware_no_release_fits_falls_back_to_the_cpu(tmp_path, recording_console):
    """Check that a card no release fits gets no install and the CPU-path warning."""
    parts = _scene(tmp_path, recording_console, hardware="ancient")

    assert parts.locator.provision(K_CFG, dry_run=False, console=parts.console) is False

    assert parts.vendor.installed == []
    assert parts.console.texts("warn") == [
        "No published Fake release fits ancient; update the driver, or set "
        f"{K_OVERRIDE}. The build uses the CPU path."]


def test_the_release_fits_the_architectures_that_were_chosen(parts):
    """Check that the choice, and not the cards of the machine, picks the release."""
    parts.locator.provision(K_CFG, False, parts.console, ("old",))

    assert parts.vendor.installed == ["1.0"]


def test_an_architecture_without_a_card_gets_its_toolkit(tmp_path, recording_console):
    """Check that a machine whose driver reports no card can compile for one."""
    scene = _scene(tmp_path, recording_console, hardware=None)

    scene.locator.provision(K_CFG, False, scene.console, ("new",))

    assert scene.vendor.installed == ["2.0"]


K_OWN = Path("own-toolkit")


def _own_scene(tmp_path: Path, recording_console, **options):
    """Return a scene whose user installed a toolkit and named it in the root variable."""
    scene = _scene(tmp_path, recording_console, toolkit_roots=[K_OWN], **options)
    scene.process[K_ROOT_VARIABLE] = str(K_OWN)
    return scene


@pytest.mark.parametrize("dry_run", [False, True])
def test_a_toolkit_of_the_user_that_serves_the_cards_stays(tmp_path, recording_console, dry_run):
    """Check that nothing is chosen, installed, recorded or named, and that the run says so."""
    scene = _own_scene(tmp_path, recording_console)

    assert scene.locator.provision(K_CFG, dry_run, scene.console) is True

    assert (scene.vendor.chosen, scene.vendor.installed, scene.choices.read()) == ([], [], None)
    assert (scene.process[K_ROOT_VARIABLE], scene.user.read(K_ROOT_VARIABLE)) == (str(K_OWN), None)
    assert scene.console.texts("info") == [
        f"The Fake toolkit at {K_OWN} serves new and stays in use."]


def test_a_toolkit_of_the_user_that_does_not_serve_the_cards_is_passed_over(
        tmp_path, recording_console):
    """Check that the run names it and installs the release the cards need."""
    scene = _own_scene(tmp_path, recording_console, unfit_roots=[K_OWN])

    scene.locator.provision(K_CFG, False, scene.console)

    assert scene.vendor.installed == ["2.0"]
    assert f"The Fake toolkit at {K_OWN} does not serve new." in scene.console.texts("info")


def test_the_override_goes_before_a_toolkit_of_the_user(tmp_path, recording_console):
    """Check that a release somebody asked for is installed beside a fitting one."""
    scene = _own_scene(tmp_path, recording_console)
    scene.process[K_OVERRIDE] = "1.0"

    assert scene.locator.locate_for(K_CFG, ()) is None
    scene.locator.provision(K_CFG, False, scene.console)

    assert scene.vendor.installed == ["1.0"]


def test_a_failed_download_beside_a_toolkit_that_serves_is_no_failure(
        tmp_path, recording_console):
    """Check that kernels still have the user's toolkit when the release asked for is not there."""
    scene = _own_scene(tmp_path, recording_console)
    scene.process[K_OVERRIDE] = "9.9"

    assert scene.locator.provision(K_CFG, False, scene.console) is True

    assert scene.console.texts("warn") == [
        f"Fake toolkit not installed: no release 9.9; the toolkit at {K_OWN} stays in use."]


@pytest.mark.parametrize(("unfit", "found"), [((), True), ((K_OWN,), False)])
def test_locate_for_returns_only_a_toolkit_that_serves(tmp_path, recording_console, unfit, found):
    """Check that a toolkit that is here and does not fit counts as one to install."""
    scene = _own_scene(tmp_path, recording_console, unfit_roots=unfit)

    assert (scene.locator.locate_for(K_CFG, ("new",)) is not None) is found


def test_locate_for_finds_nothing_on_a_machine_without_a_toolkit(parts):
    """Check that no question about fitting is asked."""
    assert parts.locator.locate_for(K_CFG, ()) is None


def test_the_release_a_setup_chose_counts_where_none_serves_every_card(tmp_path, recording_console):
    """Check two cards no single release covers: the one that was chosen is not missing."""
    chosen = tmp_path / "toolkits" / "2.0"
    scene = _scene(tmp_path, recording_console, unfit_roots=[chosen])
    scene.locator.provision(K_CFG, False, scene.console)

    assert scene.locator.locate_for(K_CFG, ()).root == chosen
    assert scene.locator.locate_for(K_CFG, ("old",)) is None
