# Changelog

## Unreleased

- 2026-12-31 — toolchains: Changed the default SYCL toolchain from intel-llvm to sushisycl, a breaking change; run `setup` again after the upgrade (`config.py`).
- 2026-12-31 — toolchains: Documented that an NVIDIA GPU below sm_70 and an AMD GPU below gfx10 need intel-llvm, which the `toolchain` command selects (`SYCL_TOOLCHAINS.md`).
- 2026-12-31 — toolchains: Upgraded the SushiSYCL that `setup` installs from v0.0.4 to v0.1.0 (`base.deps.toml`).

## v0.33.0 — 2026-12-31

- 2026-12-31 — backlog: Changed the request for a `P2` or `P3` entry from a window to a question at the terminal, and added `--approved` with the owner's words (`owner_dialog.py`, `editor.py`).
- 2026-12-31 — tools: Added `check_secrets`, which fails on a private key and on a token with its issuer's prefix (`check_secrets.py`).
- 2026-12-31 — tools: Added `check_agent_files`, which limits the size and checks the traps of an `AGENTS.md` that has a `Packs:` line (`check_agent_files.py`).
- 2026-12-31 — tools: Added `check_duplication`, which prints the code a change copies and never fails (`check_duplication.py`, `clones.py`).
- 2026-12-31 — tools: Added notes, the findings of a rule that can be wrong, which `check` prints and which fail nothing (`checker.py`, `check_all.py`).
- 2026-12-31 — hooks: Added to the commit-msg hook the list of cases, assertions and skips a `fix` or a `feat` takes from the tests (`weakened_tests.py`).
- 2026-12-31 — tools: Removed the rule that asked for a test file per header or source file; its known findings give a note until they are deleted (`check_test_mirror.py`, `known_findings.py`).
- 2026-12-31 — tools: Made the test mirror accept the integration tests of a Rust crate whose source is in `src/` (`check_test_mirror.py`).
- 2026-12-31 — tools: Made `check_agnostic` refuse a control character in a pattern, such as the backspace a shell makes of `\b` (`check_agnostic.py`).
- 2026-12-31 — trees: Changed the name of a build tree to `<compiler>-<type>` and the words of its flags, with no `default`; a tree configured under its old name is used on (`tree_name.py`).
- 2026-12-31 — trees: Added `TreeCatalog`, the kinds of tree a CLI makes, which `register_clean_command` takes as `catalog=` in place of its five tables of names, now deprecated (`tree_catalog.py`).
- 2026-12-31 — trees: Added `compiler=` to `register_package_command` and `register_ship_command`, in place of the deprecated `tree_name=` (`packed_tree.py`).
- 2026-12-31 — trees: Removed `select_trees`, `toolchain_folder` and `TreeVariants.folder`, a breaking change; the catalog and the tree name replace them (`clean_command.py`).
