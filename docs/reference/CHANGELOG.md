# Changelog

## Unreleased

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

## v0.32.4 — 2026-12-30

- 2026-12-30 — deps: Raised the SushiSYCL that `setup` installs to v0.0.4, whose kernels compute with `std::complex` on Linux and Windows (`base.deps.toml`).
- 2026-12-30 — cli: Fixed `clean` leaving a build tree that holds a file whose path is over 260 characters, as an interrupted build on Windows does (`cmake_driver.py`).
- 2026-12-30 — tools: Made the check fail a test file name under which no `unittest` case ran, and turned three such files of `tests/tools` into cases (`run_suite.py`, `K_EXTRA_TEST_FOLDERS`).
- 2026-12-30 — tools: Made the test mirror ask for a test of each Rust file under `source/` that holds a function and is public or in a program, and fail a Rust test without such a file (`check_test_mirror.py`).
- 2026-12-30 — tools: Made the test mirror ask for a test of the Python, TypeScript and Rust sources of each program under `applications/` (`check_test_mirror.py`).
- 2026-12-30 — tools: Made the documentation check read the names of Rust sources, and ask a Rust example for its `Source:` line (`check_docs_truth.py`).
