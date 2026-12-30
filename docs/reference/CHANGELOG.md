# Changelog

## Unreleased

- 2026-12-30 — cmake: Improved `std::atomic` on Windows with clang 23, which called a function for every load and store: `sushi_pin_abi()` compiles with `-mcx16` (`SushiAbiPinning.cmake`).

## v0.32.1 — 2026-12-30

- 2026-12-30 — cmake: Added `sushi_sycl_brings_gpu_tools()`, by which a build on SushiSYCL compiles for an NVIDIA GPU on a machine without the CUDA toolkit (`SushiSyclTarget.cmake`).
