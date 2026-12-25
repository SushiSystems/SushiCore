# options.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Declares the options every ``test`` command shares, so a CLI that keeps its own command spells them alike."""

from __future__ import annotations


def label_option() -> "typer.models.OptionInfo":
    """Returns the default of the ``--label`` parameter, a ``List[TestLabel]`` that may be None."""
    import typer

    return typer.Option(
        None, "--label", "-l", case_sensitive=False,
        help="Size label to run, repeatable: small, medium, large or quarantined. "
             "Default: small and medium; large needs --filter or --all.")


def filter_option() -> "typer.models.OptionInfo":
    """Returns the default of the ``--filter`` parameter, an ``Optional[str]``."""
    import typer

    return typer.Option(None, "--filter", "-f", metavar="FILTER",
                        help="GoogleTest filter over 'Suite.Case' names: globs joined by ':', then '-' and the "
                             "globs to leave out, as in 'Small_*:Medium_*-*Slow*'.")


def repeat_option() -> "typer.models.OptionInfo":
    """Returns the default of the ``--repeat`` parameter, an ``int``."""
    import typer

    return typer.Option(0, "--repeat", "-r", min=0, metavar="N",
                        help="Re-run each test up to N times, stopping on the first failure.")


def jobs_option() -> "typer.models.OptionInfo":
    """Returns the default of the ``--jobs`` parameter, an ``Optional[int]``."""
    import typer

    return typer.Option(None, "--jobs", "-j", min=1, metavar="N",
                        help="Run up to N tests concurrently (ctest --parallel). Default: the build_jobs "
                             "config key, else the hardware threads less four, at least one; free "
                             "memory may lower either.")


def all_option() -> "typer.models.OptionInfo":
    """Returns the default of the ``--all`` parameter, a ``bool``."""
    import typer

    return typer.Option(False, "--all", help="Run every size, the large tests included.")


def shuffle_option() -> "typer.models.OptionInfo":
    """Returns the default of the ``--shuffle/--no-shuffle`` parameter, a ``bool`` that is on."""
    import typer

    return typer.Option(True, "--shuffle/--no-shuffle",
                        help="Run the tests of each program in a random order and print the seed.")


def seed_option() -> "typer.models.OptionInfo":
    """Returns the default of the ``--seed`` parameter, an ``Optional[int]``."""
    import typer

    return typer.Option(None, "--seed", min=1, max=99999, metavar="N",
                        help="Shuffle with this seed, to repeat a failing order. Default: a new random one.")
