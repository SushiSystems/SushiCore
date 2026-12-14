# Changelog

## Unreleased

- 2026-12-15 — unlinked: Left Unity projects out: every file in a Unity project folder is a root, and the orphan .meta rule and the Unity collectors are gone (`unity_cs.py`).

## v0.25.3 — 2026-12-15

- 2026-12-15 — unlinked: Kept the Unity assets whose script type a FindAssets t: filter names (`unity_type_discovery_collector.py`).
- 2026-12-15 — unlinked: Kept the assets that a binary Unity file names by GUID, such as a TerrainData's grass textures (`unity_binary_reference_collector.py`).
- 2026-12-15 — design: Kept a phase id that is not a number in an open topic's status instead of dropping it (`model.py`).
