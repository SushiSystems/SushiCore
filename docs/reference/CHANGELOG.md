# Changelog

## Unreleased

- 2026-12-25 — cmake: Fixed `sushi_sycl_target(OPTIONS_OF)` leaving the chosen devices out on icx-cl, where the named target carries no option (`SushiSyclTarget.cmake`).
- 2026-12-25 — cmake: Fixed a consumer's kernels being compiled for AdaptiveCpp's default devices instead of those of the library it links (`sycl_toolchains/package/AdaptiveCpp.cmake`).

## v0.28.0 — 2026-12-25

- 2026-12-25 — provision: Changed `ToolchainSelection` to a set of toolchain names, `toolchains`, and `gpu`; the field per toolchain is gone (`toolchain_selection.py`).
- 2026-12-25 — provision: Replaced `selection.COMPONENTS` and `toolchain_keys()` with `components()` and the names of the one toolchain table (`toolchains/registry.py`).
- 2026-12-25 — provision: Removed `find_sycl_compiler`, `find_configured_toolchain` and `discover_installed_toolchains`; each toolchain's class answers now (`toolchains/building/`).
- 2026-12-25 — provision: Moved the installed SYCL compiler's lookup, `active_sycl_compiler`, out of `probe.py` (`toolchain_status.py`).
- 2026-12-25 — provision: Fixed a package of another SYCL toolchain being reused when an environment variable had chosen the toolchain; its key holds the toolchain now (`package_key.py`).
- 2026-12-25 — provision: Added `build_environment` to `[module]`, the variables a library's build reads; the package key holds the set ones with their values (`package_key.py`).
- 2026-12-25 — stack_config: Refused an unknown `toolchain` with the list of the known ones; the default was built before (`stack_config.py`).
- 2026-12-25 — nested_build: Changed a library built for another module to take that module's toolchain and, unless it picks its own, its compiler (`nested_build.py`).
- 2026-12-25 — command_surface: Added `toolchain`, which lists and chooses the SYCL toolchain of a module and of the libraries it builds (`toolchain_command.py`).
- 2026-12-25 — toolchain_tree: Added a build tree per toolchain, and the refusal of a tree another toolchain built (`toolchain_tree.py`).
- 2026-12-25 — clean_command: Added `clean --toolchain`, and the trees of every toolchain to a `clean` without a filter (`clean_command.py`).
- 2026-12-25 — build_env: Fixed the cached environment of one oneAPI being used after a setting named another (`build_env.py`).
- 2026-12-25 — cmake: Changed the toolchain's name to `SUSHI_SYCL_TOOLCHAIN`; `SushiRuntime_SYCL_TOOLCHAIN` and `SushiRuntime::gpu_offload` are not read (`SushiSyclToolchains.cmake`).
- 2026-12-25 — cmake: Changed a package to register its toolchain and devices in global properties, so SushiRuntime v0.10.0 needs `SUSHI_SYCL_TARGETS` (`SushiSyclTarget.cmake`).
- 2026-12-25 — cmake: Refused a `DEVICE_SOURCES` entry that is no source of the target, whose options CMake dropped without a word (`SushiSyclTarget.cmake`).
- 2026-12-25 — cmake: Added the SYCL library to `IntelSYCL::SYCL_CXX` on intel-llvm, so a program without a kernel links without `-fsycl` (`package/IntelLlvm.cmake`).
- 2026-12-25 — cmake: Refused devices stated after AdaptiveCpp was found; the units compiled for the devices of its package (`sycl_toolchains/AdaptiveCpp.cmake`).
- 2026-12-25 — cmake: Added one file per SYCL toolchain; on `sushisycl` a source outside `DEVICE_SOURCES` compiles for the host alone (`cmake/sycl_toolchains/`).
- 2026-12-25 — cmake: Added the questions a library asks in place of a toolchain's name, `sushi_sycl_per_source()` among them (`SushiSyclTarget.cmake`).
- 2026-12-25 — build_report: Fixed the report of a build before which Ninja had rewritten its log, which showed 0 edges; `ninja_log_offset` is deprecated, use `mark_ninja_log` (`ninja_log.py`).
- 2026-12-25 — cmake: Added `sushi_tier_warnings()`, which gives a target outside the tiers the warnings of a tier module (`cmake/SushiTierLibraries.cmake`).
- 2026-12-23 — testing: Fixed `test --filter` for a filter too long for a command line, which reported a missing executable; the filter goes in a file (`filter_argument.py`).
- 2026-12-23 — testing: Kept the caller's `--filter` in the rerun of a shard that wrote no result file; the whole shard ran before (`rerun.py`, `filtered_run.py`).
- 2026-12-23 — tree_reuse: Refused a build tree whose folder was renamed after its configure, and named the path it was configured at (`tree_reuse.py`).
