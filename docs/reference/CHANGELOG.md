# Changelog

## Unreleased

## v0.34.0 — 2026-12-31

- 2026-12-31 — toolchains: Changed the default SYCL toolchain from intel-llvm to sushisycl, a breaking change; run `setup` again after the upgrade (`config.py`).
- 2026-12-31 — toolchains: Documented that an NVIDIA GPU below sm_70 and an AMD GPU below gfx10 need intel-llvm, which the `toolchain` command selects (`SYCL_TOOLCHAINS.md`).
- 2026-12-31 — toolchains: Upgraded the SushiSYCL that `setup` installs from v0.0.4 to v0.1.0 (`base.deps.toml`).
