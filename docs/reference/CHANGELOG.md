# Changelog

## Unreleased

- 2026-12-25 — testing: Fixed `test` opening a Windows error window per shard when a library of a test program is missing; `ctest_run` stops first with one line (`start_check.py`, `loader_errors.py`).
- 2026-12-25 — build: Fixed a run not finding SushiSYCL's libraries without `sushisycl_root`; the environment reads the package from the tree's CMake cache (`build_env.py`, `sushi_sycl.py`).

## v0.28.1 — 2026-12-25

- 2026-12-25 — cmake: Fixed `sushi_sycl_target(OPTIONS_OF)` leaving the chosen devices out on icx-cl, where the named target carries no option (`SushiSyclTarget.cmake`).
- 2026-12-25 — cmake: Fixed a consumer's kernels being compiled for AdaptiveCpp's default devices instead of those of the library it links (`sycl_toolchains/package/AdaptiveCpp.cmake`).
