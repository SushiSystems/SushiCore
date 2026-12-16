# Changelog

## Unreleased

## v0.25.5 — 2026-12-16

- 2026-12-16 — provision: Added `[module].abi` and `[module].own_toolchain`, so a consumer takes a C-ABI library as a package built with the library's own compiler (`DEPENDENCY_FRAGMENT.md`).

## v0.25.4 — 2026-12-15

- 2026-12-15 — unlinked: Left Unity projects out: every file in a Unity project folder is a root, and the orphan .meta rule and the Unity collectors are gone (`unity_cs.py`).
