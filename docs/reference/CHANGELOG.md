# Changelog

## Unreleased

- 2026-11-29 — release_manifest: Added the release manifest of a binary install: its format, its file digests and its Ed25519 signature (`source/sushicore/release_manifest`).
- 2026-11-29 — cmake: Reconfigured a build tree from an empty cache when the build program its cache names, such as ninja, is no longer on disk (`cmake_cache.py`, `cmake_driver.py`).
- 2026-11-29 — provisioning: Named git's ownership refusal in `doctor`, for the module and its siblings, with the `safe.directory` command as the fix (`provision/git_trust_check.py`, `provision/git_client.py`).

## v0.19.2 — 2026-11-29

- 2026-11-29 — tools: Ran the pre-commit checks in the working tree and dropped the index copy written beside the repository (`tools/hooks/pre_commit.py`).

