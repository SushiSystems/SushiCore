# test_purpose_rule.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What a command builds for: the command decides, the settings outrank it, the option outranks both."""

from __future__ import annotations

import pytest

from sushicore.build_purpose import Purpose, choose_purpose, default_purpose
from sushicore.errors import ConfigError

pytestmark = pytest.mark.small

K_THIS, K_ANY = Purpose.THIS_MACHINE, Purpose.ANY_MACHINE


@pytest.mark.parametrize(("command", "expected"), [
    ("configure", K_THIS), ("build", K_THIS), ("test", K_THIS), ("run", K_THIS),
    ("bench", K_THIS), ("setup", K_THIS), ("package", K_ANY), ("ship", K_ANY),
    ("report kit", K_ANY),
])
def test_a_command_alone_decides_when_nobody_says_otherwise(command, expected):
    assert (default_purpose(command), choose_purpose(command)) == (expected, expected)


@pytest.mark.parametrize("command", ["build", "package"])
@pytest.mark.parametrize("purpose", list(Purpose))
def test_the_setting_outranks_the_command(command, purpose):
    assert choose_purpose(command, purpose.value) is purpose


@pytest.mark.parametrize("command", ["build", "package"])
@pytest.mark.parametrize("setting", ["", "this-machine", "any-machine"])
@pytest.mark.parametrize("asked", list(Purpose))
def test_the_option_outranks_the_setting(command, setting, asked):
    assert choose_purpose(command, setting, asked) is asked


def test_the_setting_is_read_without_regard_to_case_and_blanks():
    assert choose_purpose("build", " Any-Machine ") is K_ANY


def test_a_setting_that_names_no_purpose_is_refused_with_the_names_it_takes():
    with pytest.raises(ConfigError) as error:
        choose_purpose("build", "everywhere")
    assert str(error.value) == ("runs_on is 'everywhere'; it takes this-machine or any-machine, "
                                "from the settings or from SUSHI_RUNS_ON.")
