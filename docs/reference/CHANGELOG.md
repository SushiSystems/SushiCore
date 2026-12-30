# Changelog

## Unreleased

- 2026-12-30 — tools: Made the check fail a test file in which no `unittest` case ran, and turned three such files of `tests/tools` into cases (`run_suite.py`, `K_EXTRA_TEST_FOLDERS`).

## v0.32.3 — 2026-12-30

- 2026-12-30 — deps: Raised the SushiSYCL that `setup` installs to v0.0.3, which lets `ptxas` unroll loops whose length a kernel reads at run time on NVIDIA GPUs (`base.deps.toml`).
