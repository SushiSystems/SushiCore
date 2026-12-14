# Changelog

## Unreleased

- 2026-12-15 — unlinked: Kept the Unity assets whose script type a FindAssets t: filter names (`unity_type_discovery_collector.py`).
- 2026-12-15 — unlinked: Kept the assets that a binary Unity file names by GUID, such as a TerrainData's grass textures (`unity_binary_reference_collector.py`).
- 2026-12-15 — design: Kept a phase id that is not a number in an open topic's status instead of dropping it (`model.py`).

## v0.25.2 — 2026-12-15

- 2026-12-15 — backlog: Made the late lines of check --report name the design topic of each entry (`command_read.py`, B-244).
- 2026-12-15 — documentation: Described trace_key, InstallAdditions.is_empty and the 256 KB limit on what an adapter reads (B-243).
- 2026-12-15 — unlinked: Stopped reporting a private name that a Protocol declares, such as the _ENV_OVERRIDES that sushicore.diag reads (B-245).
- 2026-12-15 — unlinked: Moved the C++ include graph, the Python private definitions and the Unity scene guard behind FactCollector and StackRule in adapters/ (B-242).
- 2026-12-15 — design: Made every phase command rewrite an open topic's status from its table, three or more phases in a row as a range (`store.py`, `model.py`).
