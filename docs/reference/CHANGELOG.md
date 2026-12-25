# Changelog

## Unreleased

- 2026-12-25 — cmake: Fixed each build on Linux linking all programs again in a tree configured for `intel-llvm` or `oneapi`, for objects the driver had deleted after the last link (`Dpcpp.cmake`).
- 2026-12-25 — testing: Made `test` name the tests that register no `TIMEOUT` and so run under the limit of the largest size selected (`shard_registrations.py`, B-231).
- 2026-12-25 — proc: Fixed a command stopped at its timeout leaving the processes it had started running (`process_tree.py`).
- 2026-12-25 — mutate_diff: Fixed test processes outliving a stopped run, and stopped running every test for a file that no test imports (`mutate_diff.py`, B-200).
- 2026-12-25 — build_gate: Fixed every compile waiting for ever behind a dead edge whose process id another program had taken (`process_start.py`, B-223).
- 2026-12-25 — checking: Fixed `rule_ci_installs_the_bound` taking a release candidate for its final release, and passing `SushiCore` written with capitals (`check_sushicore_pin.py`).
- 2026-12-25 — diag: Fixed `config` calling a setting that a build above chose the default; it names the variable, such as `SUSHISTACK_CXX` (`diag.py`).
- 2026-12-25 — testing: Fixed a filtered run passing without running its cases when an earlier run had listed other suites or sizes of their program (`program_cases.py`, B-263).
- 2026-12-25 — tests: Refused a `small` test that takes `tmp_path`; 60 did, and one took over a second on a slow disk and stopped a release run (`tests/conftest.py`).

## v0.29.1 — 2026-12-25

- 2026-12-25 — cmake_driver: Fixed `tree_is_current` answering yes for a stale tree with `CONFIGURE_DEPENDS` globs, and no for a finished one without them that copies DLLs in every build (`ninja_dry_run.py`).
- 2026-12-25 — checking: Added a rule to `check_sushicore_pin` that refuses a `.github/constraints.txt` below the release the CLI requires, since pip then installs neither (`check_sushicore_pin.py`).
- 2026-12-25 — cmake_driver: Changed `tree_is_current` to answer no for a Ninja Multi-Config tree, which it asked of the default configuration alone (`cmake_driver.py`).
