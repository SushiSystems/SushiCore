# Changelog

## Unreleased

- 2026-12-23 — provision: Fixed a build that found no `sl` or `sp` command after `setup`: a library's CLI now runs from its checkout, never from `PATH` (`sushi_packages/library_cli.py`).

## v0.27.0 — 2026-12-23

- 2026-12-23 — cli: Added `refuse_unfit_tree`, which judges a build tree in one call before a CLI configures it (`source/sushicore/tree_guard.py`).
- 2026-12-23 — cli: Added a cache reader argument to `refuse_another_build_type` (`source/sushicore/build_tree.py`).
- 2026-12-23 — cmake: Fixed `sushi_unity_tests(... SKIP ...)` setting a property CMake does not read, so skipped sources were batched anyway (`SushiUnityBuild.cmake`).
- 2026-12-23 — cmake: Fixed `sushi_build_policy()` failing a configure whose toolchain cannot link with lld, such as oneAPI `icx` on Linux (`SushiBuildPolicy.cmake`).
- 2026-12-23 — backlog: Required `--because` when `set` raises an entry to P0 or P1, and wrote it into the detail file (`source/sushicore/backlog/editor.py`).
- 2026-12-23 — backlog: Removed the allow-all default of `BacklogEditor`; `owner_allows` is now required (`source/sushicore/backlog/editor.py`).
- 2026-12-23 — command_surface: Made `map` a canonical verb, so `assert_registers_verbs` now fails a CLI without it (`command_groups.py`).
- 2026-12-23 — command_surface: Added `registrars` to `register_records_commands`, so a caller replaces what adds a group (`records_commands.py`).
- 2026-12-23 — clean: Fixed a tree feature whose word has a hyphen stopping `clean` from being declared (`source/sushicore/clean_command.py`).
- 2026-12-23 — commands: Added a cache reader argument to `TreeVariants.refuse_another_variant` (`source/sushicore/tree_variants.py`).
- 2026-12-23 — provision: Removed `gpu.windows_installer`, `gpu.windows_installer_memory` and `checks.stale_gate_launcher_check`, which nothing called.
- 2026-12-23 — provision: Removed `package_mirror.sync_tree_changed` and the package rebuild branch that no build reached (`package_builder.py`).
- 2026-12-23 — commands: Released `tree_variants` in v0.26.0, which four library CLIs now require as their floor (B-258).
