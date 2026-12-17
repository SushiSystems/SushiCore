# Changelog

## Unreleased

- 2026-12-17 — map: Added `map problems --check`, which exits with status 1 on any finding, for a repository's check command (`sushicore.map`).
- 2026-12-17 — map: Fixed false undeclared and unused findings for headers-only links, header bundles, module internals, links on wrapper-made targets, outside packages and includes inside raw strings (B-251, `ad230b3`).

## v0.25.7 — 2026-12-17

- 2026-12-17 — map: Left test programs out of the undeclared and unused findings, since a project's test macro links for them (`sushicore.map`).
- 2026-12-17 — map: Added a dependency map for CMake repositories: a zoomable window of its modules, folders and files, and terminal answers for who depends on whom (`sushicore.map`).
