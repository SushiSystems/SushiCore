# Changelog

## Unreleased

## v0.27.1 — 2026-12-23

- 2026-12-23 — provision: Fixed a build that found no `sl` or `sp` command after `setup`: a library's CLI now runs from its checkout, never from `PATH` (`sushi_packages/library_cli.py`).
