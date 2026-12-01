# Changelog

## Unreleased

- 2026-12-01 — checkers: Made `backlog check` fail an entry past the age limit of its priority (B-226, `source/sushicore/backlog/check.py`).
- 2026-12-01 — hooks: Refused a commit subject that does not follow `type(scope): sentence` with an allowed type (B-227, `source/sushicore/tools/commits/commit_subject.py`).
- 2026-12-01 — checkers: Made check_changelog fail a changelog whose first section is not Unreleased (B-228, `source/sushicore/tools/documentation/check_changelog.py`).
- 2026-12-01 — testing: Gave every CTest run the timeout of the sizes it selects, 1 s, 10 s or 120 s (B-229, `source/sushicore/testing/size_timeouts.py`).
- 2026-12-01 — checkers: Failed a workflow that never runs the check command or leaves out a required platform (B-230, `source/sushicore/tools/ci/check_workflows.py`).
- 2026-12-01 — testing: Moved the backlog ID and added-case readers into modules that read no settings, so the budget reader runs without tools/settings.py (B-214, `source/sushicore/tools/testing/test_budget.py`).
- 2026-12-01 — documentation: Documented every tools/settings.py key the checkers read, gave the manual pages their Describes lines and rewrote the backlog reference for one B-<n> table (B-220, `docs/reference/BACKLOG.md`).
- 2026-12-01 — hooks: Accepted either name of an entry the ID map renames in the `Backlog:` line, and ran the package's own tests in its check (B-225, `source/sushicore/tools/hooks/commit_msg.py`).
- 2026-12-01 — tests: Added one test per conformance row C1 to C23, five of them strict expected failures that name a gap (B-218, `tests/support/test_conformance.py`).
- 2026-12-01 — backlog: Gave every entry one B-<n> ID in one table per area, removed `promote` and the known-issue columns, and added `backlog migrate`, which writes `ID_MAP.md` so old IDs still resolve (B-210, `source/sushicore/backlog`).
- 2026-12-01 — command_line: Printed every backlog and design help example and usage line in the form that runs, `python -m sushicore.backlog next` (B-211, `source/sushicore/design/__main__.py`).
- 2026-12-01 — hooks: Made the pre-commit hook check the staged copy in a temporary folder when the disk differs from the index (B-212, `source/sushicore/tools/hooks/staged_tree.py`).
- 2026-12-01 — settings: Wrote the agent block between markers in AGENTS.md on every settings run, in SushiSkills (B-213, `source/sushicore/tools/settings.py`).
- 2026-12-01 — checkers: Required K_TOOLING_MINIMUM_VERSION to equal the CLI pin (B-215, `source/sushicore/tools/checking/check_sushicore_pin.py`).
- 2026-12-01 — packaging: Required Python 3.11, read TOML with `tomllib` only and dropped the `tomli` dependency (B-216, `pyproject.toml`).
- 2026-12-01 — checkers: Named SushiCore in its own licence headers and made `check_source_comments` report a licence block that names another project (B-217, `source/sushicore/tools/documentation/check_source_comments.py`).
- 2026-12-01 — check: Ran the check from the root's own source when the root holds the sushicore package (B-219, `source/sushicore/tools/own_source.py`).
- 2026-12-01 — testing: Ran the package's budget reader with `python -m` and added `sushi_test_support(<target>)` for `tolerance.hpp` (B-214, `source/sushicore/cmake/SushiTestSupport.cmake`).
- 2026-11-30 — release_manifest: Added `InstallAdditions`, the files and folders a placed install gains, to `verify_release`, and gave its refusals their reason and files as data (`source/sushicore/release_manifest`).
- 2026-11-30 — provision: Installed LLVM's licence text into every llvm-sycl install `install_intel_llvm` returns, one already on disk included, and warned once where it cannot (`source/sushicore/provision/toolchains/intel_llvm.py`).
- 2026-11-30 — provision: Installed intel/llvm's own licence text into an llvm-sycl install that lacks it, from the adapter build's checkout at the pinned commit (`source/sushicore/provision/gpu/adapter_builder.py`).

## v0.20.0 — 2026-11-30

- 2026-11-29 — release_manifest: Added the release manifest of a binary install: its format, its file digests and its Ed25519 signature (`source/sushicore/release_manifest`).
- 2026-11-29 — cmake: Reconfigured a build tree from an empty cache when the build program its cache names, such as ninja, is no longer on disk (`cmake_cache.py`, `cmake_driver.py`).
- 2026-11-29 — provisioning: Named git's ownership refusal in `doctor`, for the module and its siblings, with the `safe.directory` command as the fix (`provision/git_trust_check.py`, `provision/git_client.py`).
