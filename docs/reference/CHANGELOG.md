# Changelog

## Unreleased

- 2026-12-25 — build_report: Fixed the report of a build before which Ninja had rewritten its log, which showed 0 edges; `ninja_log_offset` is deprecated, use `mark_ninja_log` (`ninja_log.py`).
- 2026-12-25 — cmake: Added `sushi_tier_warnings()`, which gives a target outside the tiers the warnings of a tier module (`cmake/SushiTierLibraries.cmake`).
- 2026-12-23 — testing: Fixed `test --filter` for a filter too long for a command line, which reported a missing executable; the filter goes in a file (`filter_argument.py`).
- 2026-12-23 — testing: Kept the caller's `--filter` in the rerun of a shard that wrote no result file; the whole shard ran before (`rerun.py`, `filtered_run.py`).
- 2026-12-23 — tree_reuse: Refused a build tree whose folder was renamed after its configure, and named the path it was configured at (`tree_reuse.py`).

## v0.27.1 — 2026-12-23

- 2026-12-23 — provision: Fixed a build that found no `sl` or `sp` command after `setup`: a library's CLI now runs from its checkout, never from `PATH` (`sushi_packages/library_cli.py`).
