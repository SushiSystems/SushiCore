# Changelog

## Unreleased

- 2026-11-29 — provision: Added the `which`, `existing` and `runs` seams to `WindowsProbePlan`, so its small tests read neither PATH, the disk nor a compiler (`provision/probe_plans/windows.py`, RW-208).

## v0.19.0 — 2026-11-28

- 2026-11-28 — backlog: Removed `backlog import`, `BacklogImporter`, `ImportResult` and the check for the retired files, deprecated since 0.15.0, which no repository needs now (`backlog/`, RW-133).
