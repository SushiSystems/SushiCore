# Changelog

## Unreleased

- 2026-12-30 — deps: Raised the SushiSYCL that `setup` installs to v0.0.4, whose kernels compute with `std::complex` on Linux and Windows (`base.deps.toml`).
- 2026-12-30 — cli: Fixed `clean` leaving a build tree that holds a file whose path is over 260 characters, as an interrupted build on Windows does (`cmake_driver.py`).
- 2026-12-30 — tools: Made the check fail a test file name under which no `unittest` case ran, and turned three such files of `tests/tools` into cases (`run_suite.py`, `K_EXTRA_TEST_FOLDERS`).
- 2026-12-30 — tools: Made the test mirror ask for a test of each Rust file under `source/` that holds a function and is public or in a program, and fail a Rust test without such a file (`check_test_mirror.py`).
- 2026-12-30 — tools: Made the test mirror ask for a test of the Python, TypeScript and Rust sources of each program under `applications/` (`check_test_mirror.py`).
- 2026-12-30 — tools: Made the documentation check read the names of Rust sources, and ask a Rust example for its `Source:` line (`check_docs_truth.py`).

## v0.32.3 — 2026-12-30

- 2026-12-30 — deps: Raised the SushiSYCL that `setup` installs to v0.0.3, which lets `ptxas` unroll loops whose length a kernel reads at run time on NVIDIA GPUs (`base.deps.toml`).
