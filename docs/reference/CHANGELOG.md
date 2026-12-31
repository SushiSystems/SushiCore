# Changelog

## Unreleased

- 2026-12-31 — backlog: Changed the request for a `P2` or `P3` entry from a window to a question at the terminal, and added `--approved` with the owner's words (`owner_dialog.py`, `editor.py`).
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
