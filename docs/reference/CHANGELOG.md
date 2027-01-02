# Changelog

## Unreleased

- 2027-01-02 — tools: Fixed `check_docs_layout.py` to skip gitignored, hidden and ignored-only folders inside a skills directory (`check_docs_layout.py`).
- 2027-01-02 — docs_bundle: Removed architecture from `K_SECTIONS` and agent from record folders (`publish_list.py`, `page_order.py`, `DOCS_BUNDLE.md`).
- 2027-01-02 — tools: Retired `architecture` and `agent` folders in the documentation and unlinked checkers (`check_docs_layout.py`, `check_design_topics.py`, `record_reminder.py`).

- 2027-01-01 — tools: Renamed the classes that spelled an acronym as a word, such as `ConsoleApi` to `ConsoleAPI`; `ApiSource` and `ApiReferenceError` of `sushicore.docs_bundle` stay for one release with a deprecation warning.
- 2027-01-01 — tools: Added a checker that fails a declared name spelling an acronym as a word, such as `BodyId` for `BodyID`, in C++, CMake, Python, Rust, TypeScript and C# (`check_acronyms.py`, `K_ACRONYMS`, `K_ACRONYM_ALLOWED_NAMES`).

## v0.34.0 — 2026-12-31

- 2026-12-31 — toolchains: Changed the default SYCL toolchain from intel-llvm to sushisycl, a breaking change; run `setup` again after the upgrade (`config.py`).
- 2026-12-31 — toolchains: Documented that an NVIDIA GPU below sm_70 and an AMD GPU below gfx10 need intel-llvm, which the `toolchain` command selects (`SYCL_TOOLCHAINS.md`).
- 2026-12-31 — toolchains: Upgraded the SushiSYCL that `setup` installs from v0.0.4 to v0.1.0 (`base.deps.toml`).
