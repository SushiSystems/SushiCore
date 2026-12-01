# Changelog

## Unreleased

- 2026-11-30 — release_manifest: Added `InstallAdditions`, the files and folders a placed install gains, to `verify_release`, and gave its refusals their reason and files as data (`source/sushicore/release_manifest`).
- 2026-11-30 — provision: Installed LLVM's licence text into every llvm-sycl install `install_intel_llvm` returns, one already on disk included, and warned once where it cannot (`source/sushicore/provision/toolchains/intel_llvm.py`).
- 2026-11-30 — provision: Installed intel/llvm's own licence text into an llvm-sycl install that lacks it, from the adapter build's checkout at the pinned commit (`source/sushicore/provision/gpu/adapter_builder.py`).

## v0.20.0 — 2026-11-30

- 2026-11-29 — release_manifest: Added the release manifest of a binary install: its format, its file digests and its Ed25519 signature (`source/sushicore/release_manifest`).
- 2026-11-29 — cmake: Reconfigured a build tree from an empty cache when the build program its cache names, such as ninja, is no longer on disk (`cmake_cache.py`, `cmake_driver.py`).
- 2026-11-29 — provisioning: Named git's ownership refusal in `doctor`, for the module and its siblings, with the `safe.directory` command as the fix (`provision/git_trust_check.py`, `provision/git_client.py`).
