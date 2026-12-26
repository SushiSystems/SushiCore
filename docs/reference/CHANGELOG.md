# Changelog

## Unreleased

- 2026-12-26 — cmake: Fixed a shared library built with `intel-llvm` on Windows shutting SYCL down for the whole program when it was unloaded; it took its `DllMain` from `sycl.lib` (`IntelLlvm.cmake`).
- 2026-12-26 — map: Fixed a link only one branch of an `if()` lists being reported as undeclared; a variable holds what every branch sets (`source/sushicore/map/script_variables.py`).
- 2026-12-26 — layering: Fixed a module named through a CMake variable being read as the variable's name, so an optional dependency was reported (`check_layering.py`).

## v0.29.4 — 2026-12-26

- 2026-12-26 — cmake: Added `sushi_sycl_precompiles_kernels()` and the argument `PRECOMPILED_FROM` of `sushi_sycl_target()`, so sources with kernels share a precompiled header on SushiSYCL (`SushiSyclTarget.cmake`).
- 2026-12-26 — build_gate: Fixed the memory gate on SushiSYCL, which did not see the compiles of sources with kernels; `sushisycl++` now runs behind it as one edge (`SushiSycl.cmake`).
- 2026-12-26 — cmake: Added `sushi_build_gate()`, which gives a program that starts compilers the launcher of the memory gate, and added `--cache-option` to the gate (`SushiBuildGate.cmake`).
- 2026-12-26 — clean: Fixed a `--type` that names a tree and not a build type; it selects that tree of the chosen toolchain or of `--toolchain`, and a clean without a filter removes those of every toolchain (`clean_command.py`).
