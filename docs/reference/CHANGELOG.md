# Changelog

## Unreleased

## v0.28.1 — 2026-12-25

- 2026-12-25 — cmake: Fixed `sushi_sycl_target(OPTIONS_OF)` leaving the chosen devices out on icx-cl, where the named target carries no option (`SushiSyclTarget.cmake`).
- 2026-12-25 — cmake: Fixed a consumer's kernels being compiled for AdaptiveCpp's default devices instead of those of the library it links (`sycl_toolchains/package/AdaptiveCpp.cmake`).
