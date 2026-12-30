# Changelog

## Unreleased

## v0.32.2 — 2026-12-30

- 2026-12-30 — cmake: Improved `std::atomic` on Windows with clang++ 23, which made each load and store a function call: `sushi_pin_abi()` adds `-mcx16` for clang with the MSVC STL (`SushiAbiPinning.cmake`).
