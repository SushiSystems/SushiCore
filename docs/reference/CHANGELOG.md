# Changelog

## Unreleased

- 2026-12-30 — cli: Fixed `clean` leaving a build tree that holds a file whose path is over 260 characters, as an interrupted build on Windows does (`cmake_driver.py`).
- 2026-12-30 — tools: Made the check fail a test file in which no `unittest` case ran, and turned three such files of `tests/tools` into cases (`run_suite.py`, `K_EXTRA_TEST_FOLDERS`).
- 2026-12-30 — tools: Made the test mirror ask for a test of each public file of a Rust crate that holds a function (`check_test_mirror.py`, `rust_units.py`).
- 2026-12-30 — tools: Made the documentation check read the names of Rust sources and of Rust examples (`check_docs_truth.py`).

## v0.32.3 — 2026-12-30

- 2026-12-30 — deps: Raised the SushiSYCL that `setup` installs to v0.0.3, which lets `ptxas` unroll loops whose length a kernel reads at run time on NVIDIA GPUs (`base.deps.toml`).
