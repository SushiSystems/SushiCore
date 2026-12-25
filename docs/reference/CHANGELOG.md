# Changelog

## Unreleased

- 2026-12-26 — cmake: Added `PRECOMPILED_FROM` to `sushi_sycl_target()` and `sushi_sycl_precompiles_kernels()`, so sources with kernels share a precompiled header on SushiSYCL (`SushiSyclTarget.cmake`).
- 2026-12-26 — build_gate: Fixed the memory gate for SushiSYCL, whose compiles it did not see; `sushisycl++` now runs behind it as one edge (`build_gate.py`, `SushiSycl.cmake`).
- 2026-12-26 — cmake: Added `sushi_build_gate()`, which gives a driver the launcher of the memory gate (`SushiBuildPolicy.cmake`).
- 2026-12-26 — clean: Added the trees of each toolchain to a `--type` that names a tree and not a build type (`clean_command.py`).
## v0.29.3 — 2026-12-25

- 2026-12-25 — build_env: Added `CompilerBuildEnv`, the build environment of a module without a SYCL toolchain; it leaves `/usr/bin`, and the folder of a compiler `PATH` finds, in its place (`compiler_build_env.py`).
