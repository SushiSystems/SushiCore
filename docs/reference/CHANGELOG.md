# Changelog

## Unreleased

- 2026-11-29 — tools: Ran the pre-commit checks in the working tree and dropped the index copy written beside the repository (`tools/hooks/pre_commit.py`).

## v0.19.1 — 2026-11-29

- 2026-11-29 — provision: Added the `which`, `existing` and `runs` seams to `WindowsProbePlan`, so its small tests read neither PATH, the disk nor a compiler (`provision/probe_plans/windows.py`, RW-208).
