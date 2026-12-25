# filtered_run.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Runs the shards of a build under a case filter of the caller, which CTest cannot narrow."""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..files import Files
from .filter_argument import filter_argument
from .gtest_filter import intersect_filters
from .junit_report import junit_text
from .labels import LabelSelection
from .module_tests import ModuleTests
from .program_cases import every_pattern_is_listed, listed_suites, may_hold_a_case
from .shard_registrations import ShardRegistration, shard_registrations
from .shards import gtest_results_folder


def run_filtered_shards(module: ModuleTests, tree: Path, selection: LabelSelection, user_filter: str, *,
                        jobs: int, repeat: int, shuffle_seed: int | None, junit: Path, files: Files) -> int:
    """Run the selected shards of *tree* under *user_filter* through the module's ``run_program``.

    A shard runs with the filter narrowed to the cases its filter and *user_filter* both
    select; a shard that cannot hold such a case is not run. The listed suites of a program say so
    only when each pattern of *user_filter* reaches a listed suite. *repeat* runs the cases of each
    shard that many times, once when 0.

    Returns 0 when every shard that ran passed, otherwise 1.
    """
    suites = listed_suites(tree, files) if every_pattern_is_listed(tree, user_filter, files) else {}
    shards = [shard for shard in shard_registrations(tree, files) if selection.selects(shard.labels)
              if may_hold_a_case(suites.get((shard.program, shard.size_filter)), user_filter)]
    return _run_shards(module, tree, shards, user_filter, jobs=jobs, repeat=repeat,
                       shuffle_seed=shuffle_seed, junit=junit, files=files)


def rerun_filtered_shards(module: ModuleTests, tree: Path, names: Sequence[str], user_filter: str, *,
                          junit: Path, files: Files) -> int:
    """Run the shards *names* again under *user_filter*, one after another.

    Returns 0 when every one passed, otherwise 1.
    """
    shards = [shard for shard in shard_registrations(tree, files) if shard.name in names]
    return _run_shards(module, tree, shards, user_filter, jobs=1, repeat=0, shuffle_seed=None,
                       junit=junit, files=files)


def _run_shards(module: ModuleTests, tree: Path, shards: Sequence[ShardRegistration], user_filter: str, *,
                jobs: int, repeat: int, shuffle_seed: int | None, junit: Path, files: Files) -> int:
    """Run *shards* under *user_filter*, write their JUnit file and return 0 when each passed, else 1."""
    runs = [(shard, narrowed) for shard in shards
            for narrowed in [intersect_filters(shard.size_filter, user_filter)] if narrowed is not None]
    if not runs:
        module.console().warn(f"No shard can hold a case that matches '{user_filter}'; nothing ran.")
    accelerated = [run for run in runs if run[0].needs_accelerator]
    alone = [run for run in runs if not run[0].needs_accelerator]

    def run_in_turn(queue: list[tuple[ShardRegistration, str]]) -> list[int]:
        return [_run_shard(module, tree, shard, narrowed, repeat, shuffle_seed, files)
                for shard, narrowed in queue]

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        in_turn = pool.submit(run_in_turn, accelerated)
        alone_codes = list(pool.map(
            lambda run: _run_shard(module, tree, run[0], run[1], repeat, shuffle_seed, files), alone))
        codes_of = dict(zip((id(run) for run in alone), alone_codes))
        codes_of.update(zip((id(run) for run in accelerated), in_turn.result()))
    codes = [codes_of[id(run)] for run in runs]
    files.write_text(junit, junit_text({shard.name: code for (shard, _), code in zip(runs, codes)}))
    return 0 if all(code == 0 for code in codes) else 1


def _run_shard(module: ModuleTests, tree: Path, shard: ShardRegistration, narrowed: str, repeat: int,
               shuffle_seed: int | None, files: Files) -> int:
    """Run one shard under the filter *narrowed* and return its exit code."""
    environment = dict(shard.environment)
    if shuffle_seed is not None:
        environment.update(GTEST_SHUFFLE="1", GTEST_RANDOM_SEED=str(shuffle_seed))
    results = gtest_results_folder(tree)
    arguments = [filter_argument(narrowed, results / (shard.name + ".flags"), files), *shard.arguments,
                 f"--gtest_output=xml:{results / (shard.name + '.xml')}"]
    if repeat > 0:
        arguments.append(f"--gtest_repeat={repeat}")
    return module.run_program(shard.program, arguments, env=environment, timeout=shard.timeout)
