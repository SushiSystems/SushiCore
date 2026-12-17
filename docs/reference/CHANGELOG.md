# Changelog

## Unreleased

- 2026-12-17 — map: Left test programs out of the undeclared and unused findings, since a project's test macro links for them (`sushicore.map`).
- 2026-12-17 — map: Added a dependency map for CMake repositories: a zoomable window of its modules, folders and files, and terminal answers for who depends on whom (`sushicore.map`).

## v0.25.6 — 2026-12-17

- 2026-12-17 — provision: Fixed `setup` failing on Windows after a fetch that was refused, because the read-only files of the git clone could not be deleted. `uninstall` now reports a dependency folder it could not remove.
- 2026-12-17 — provision: Added `MachineSeams.sycl_compiler`, which replaces the probe of the active SYCL compiler.
