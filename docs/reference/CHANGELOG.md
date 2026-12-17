# Changelog

## Unreleased

## v0.25.8 — 2026-12-17

- 2026-12-17 — map: Added `map problems --check`, which exits with status 1 on any finding, for a repository's check command (`sushicore.map`).
- 2026-12-17 — map: Fixed false undeclared and unused findings for headers-only links, header bundles, module internals, links on wrapper-made targets, outside packages and includes inside raw strings (B-251, `ad230b3`).
