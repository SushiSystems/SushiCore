# Changelog

## Unreleased

- 2026-12-17 — provision: Fixed `setup` failing on Windows after a fetch that was refused, because the read-only files of the git clone could not be deleted. `uninstall` now reports a dependency folder it could not remove.
- 2026-12-17 — provision: Added `MachineSeams.sycl_compiler`, which replaces the probe of the active SYCL compiler.

## v0.25.5 — 2026-12-16

- 2026-12-16 — provision: Added `[module].abi` and `[module].own_toolchain`, so a consumer takes a C-ABI library as a package built with the library's own compiler (`DEPENDENCY_FRAGMENT.md`).
