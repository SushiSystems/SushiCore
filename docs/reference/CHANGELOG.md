# Changelog

## Unreleased

- 2026-12-14 — checkers: Added the unlinked checker to `check`, which fails a repository on an unreferenced file, page, `.meta` file, C++ header or private Python definition (`check_unlinked.py`).
- 2026-12-14 — cmake: Made a static tier module link into its tier through `SUSHI_WHOLE_ARCHIVE` on Windows, so the archive is named on the link line and a SYCL driver links its device code (`SushiTierLibraries.cmake`).
- 2026-12-12 — backlog: Each listing line, show and JSON entry, though not a late line of the check report, names the design topic its `Source` belongs to, and `list --design` filters by it (`command_context.py`, `command_read.py`).
- 2026-12-12 — design: Added `DesignStore.resolver()` and `TopicResolver`, which read the topics once and name the topic of a path, `docs/design/<TOPIC>/` paths included (`store.py`).
- 2026-12-12 — cmake: Added `<MACRO>_<TIER>_EXTERN_TEMPLATE_API` for explicit instantiation declarations (`SushiTierExport.hpp.in`).
- 2026-12-12 — cmake: Made static modules compile with `-Wall -Wextra` and added `SUSHI_TIER_WARNINGS_AS_ERRORS`, off by default (`SushiTierLibraries.cmake`).
- 2026-12-12 — cmake: Made a SYCL link run as many device-code jobs as memory holds, at most one per logical core, or `SUSHI_SYCL_DEVICE_LINK_JOBS` (`SushiSyclTarget.cmake`).
- 2026-12-12 — build: Made `request_time_traces` take object paths, which breaks a caller that passes sources; a key is absolute, so trees never cross (`build_admission.py`, `build_gate.py`).
- 2026-12-12 — provision: Removed `StaleObjectGuard` and `DigestRecord`, which breaks a caller of either; each consumer compiles from its own copy that `PackageMirror` keeps (`package_mirror.py`).
- 2026-12-10 — release_manifest: Added the optional `install_additions` key inside the signed payload, which `seal_release(..., additions)` writes (`manifest.py`).
- 2026-12-10 — release_manifest: Made `verify_release` apply `install_additions`; a manifest without the key reads and verifies as before (`reader.py`, `verification.py`).
- 2026-12-10 — build: Added `keep_jit_cache`, which keeps the SYCL runtime's compiled kernels in the build tree a program runs from (`sycl_jit_cache.py`).
## v0.24.0 — 2026-12-10

- 2026-12-10 — checkers: Removed what only the pre-commit hook used, which breaks a caller of `check --skip-history` or `SUSHICORE_GIT_ROOT`; `check` takes no option (`check_all.py`, `repo_settings.py`).
- 2026-12-10 — checkers: Removed the pre-commit hook, which breaks a caller of `sushicore.tools.hooks.pre_commit` or `staged_tree`; `install-hooks` installs the commit-msg hook and deletes the old pre-commit one (`install_hooks.py`).
- 2026-12-10 — backlog: Made the age limit report instead of fail: `backlog check` passes a late entry, `rule_late` is gone, and `--report` lists the late entries beside other faults too (`check.py`, `command_read.py`).
- 2026-12-10 — checkers: Added the `reports` table of `Checker`, whose rules `--report` prints and which never fail, and moved the closed-work grace of `check_docs_layout` into it (`checker.py`).
- 2026-12-10 — docs: Recorded the owner's ruling for option A in COMMIT_GATE, which now owns `tools/hooks` and `tools/checking` and has phase 2 built (`docs/design/COMMIT_GATE/README.md`).
