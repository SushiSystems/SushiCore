# Changelog

## Unreleased

- 2026-12-26 — cmake: Fixed a shared library built with `intel-llvm` on Windows shutting SYCL down for the whole program when it was unloaded; it took its `DllMain` from `sycl.lib` (`IntelLlvm.cmake`).
- 2026-12-26 — build_purpose: Added `--runs-on`, `runs_on` and `SUSHI_RUNS_ON`, which say whether a build is made for this machine or for any machine (`purpose_switch.py`, `purpose_rule.py`).
- 2026-12-26 — cmake: Added `sushi_sycl_portable_devices()`, the devices whose code reaches every GPU a toolchain can serve beside the cards a project is tuned for (`SushiSyclTarget.cmake`).
- 2026-12-26 — map: Fixed a link only one branch of an `if()` lists being reported as undeclared; a variable holds what every branch sets (`source/sushicore/map/script_variables.py`).
- 2026-12-26 — provision: Changed `package` to pack the Release tree (breaking); it packed the Debug tree, which `--build-dir build/default-debug` still names (`package_command.py`).
- 2026-12-26 — layering: Fixed a module named through a CMake variable being read as the variable's name, so an optional dependency was reported (`check_layering.py`).

## v0.29.4 — 2026-12-26

- 2026-12-26 — cmake: Added `sushi_sycl_precompiles_kernels()` and the argument `PRECOMPILED_FROM` of `sushi_sycl_target()`, so sources with kernels share a precompiled header on SushiSYCL (`SushiSyclTarget.cmake`).
- 2026-12-26 — build_gate: Fixed the memory gate on SushiSYCL, which did not see the compiles of sources with kernels; `sushisycl++` now runs behind it as one edge (`SushiSycl.cmake`).
- 2026-12-26 — cmake: Added `sushi_build_gate()`, which gives a program that starts compilers the launcher of the memory gate, and added `--cache-option` to the gate (`SushiBuildGate.cmake`).
- 2026-12-26 — clean: Fixed a `--type` that names a tree and not a build type; it selects that tree of the chosen toolchain or of `--toolchain`, and a clean without a filter removes those of every toolchain (`clean_command.py`).
- 2026-12-26 — cmake: Fixed a program for several NVIDIA cards loading the image of the wrong one: DPC++ gets one image, for the oldest, and SushiSYCL still one per card (`Dpcpp.cmake`).
- 2026-12-26 — cmake: Added `sushi_sycl_takes_device()` and `sushi_sycl_spell_devices()`, which tell whether the compiler knows a card and which images a list of cards gets (`SushiSyclTarget.cmake`).
- 2026-12-26 — cmake: Fixed a card newer than the compiler, such as an RTX 50, stopping the build; it gets the newest NVIDIA image the compiler can name (`Dpcpp.cmake`).
- 2026-12-26 — provision: Added `register_ship_command`: `ship` packs the programs of a repository, and `package` now names the build that makes a missing tree (`packing_command.py`).
