# Changelog

## Unreleased

- 2026-12-25 — testing: Removed `ceiling` from `run_tests`, a breaking change; it reads `ModuleTests.configured_jobs` itself, so a CLI gives that in place of `ceiling` (`session.py`).
- 2026-12-25 — job_resolution: Added a default of the caller's to `resolve_jobs`, such as `hardware_threads` for a compile the memory gate admits (`job_resolution.py`).
- 2026-12-25 — cmake: Added `sushi_sycl_names_cuda_arch()`, which answers whether the toolchain's NVIDIA device passes define `__SYCL_CUDA_ARCH__`; AdaptiveCpp's do not (`SushiSyclTarget.cmake`).
- 2026-12-25 — documentation: Made `check_docs_follow` read a range of commits without git calls for each one, 0.9 s for 525 commits in place of 111 s (`follow_history.py`).

## v0.28.2 — 2026-12-25

- 2026-12-25 — testing: Fixed `test` opening a Windows error window per shard when a library of a test program is missing; `ctest_run` stops first with one line (`start_check.py`, `loader_errors.py`).
- 2026-12-25 — build: Fixed a run not finding SushiSYCL's libraries without `sushisycl_root`; the environment reads the package from the tree's CMake cache (`build_env.py`, `sushi_sycl.py`).
