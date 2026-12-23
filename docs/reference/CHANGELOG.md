# Changelog

## Unreleased

- 2026-12-23 — cli: Added `refuse_unfit_tree`, which judges a build tree in one call before a CLI configures it (`source/sushicore/tree_guard.py`).
- 2026-12-23 — cli: Added a cache reader argument to `refuse_another_build_type` (`source/sushicore/build_tree.py`).
- 2026-12-23 — cmake: Fixed `sushi_unity_tests(... SKIP ...)` setting a property CMake does not read, so skipped sources were batched anyway (`SushiUnityBuild.cmake`).
- 2026-12-23 — cmake: Fixed `sushi_build_policy()` failing a configure whose toolchain cannot link with lld, such as oneAPI `icx` on Linux (`SushiBuildPolicy.cmake`).
- 2026-12-23 — backlog: Required `--because` when `set` raises an entry to P0 or P1, and wrote it into the detail file (`source/sushicore/backlog/editor.py`).
- 2026-12-23 — backlog: Removed the allow-all default of `BacklogEditor`; `owner_allows` is now required (`source/sushicore/backlog/editor.py`).
- 2026-12-23 — command_surface: Made `map` a canonical verb, so `assert_registers_verbs` now fails a CLI without it (`command_groups.py`).
- 2026-12-23 — command_surface: Added `registrars` to `register_records_commands`, so a caller replaces what adds a group (`records_commands.py`).
- 2026-12-23 — clean: Fixed a tree feature whose word has a hyphen stopping `clean` from being declared (`source/sushicore/clean_command.py`).
- 2026-12-23 — commands: Added a cache reader argument to `TreeVariants.refuse_another_variant` (`source/sushicore/tree_variants.py`).
- 2026-12-23 — provision: Removed `gpu.windows_installer`, `gpu.windows_installer_memory` and `checks.stale_gate_launcher_check`, which nothing called.
- 2026-12-23 — provision: Removed `package_mirror.sync_tree_changed` and the package rebuild branch that no build reached (`package_builder.py`).
- 2026-12-23 — commands: Released `tree_variants` in v0.26.0, which four library CLIs now require as their floor (B-258).

## v0.26.0 — 2026-12-23

- 2026-12-23 — command_surface: Added `register_records_commands`, which adds `backlog`, `design` and `map` under Records in one call, so a new records group needs no edit in a CLI (`source/sushicore/command_surface/records_commands.py`).
- 2026-12-23 — tools: Moved the order of the benchmark page's sections into a checker of its own, so `check_docs_layout` no longer has `rule_benchmark_sections` (`source/sushicore/tools/documentation/check_benchmark_page.py`).
- 2026-12-23 — testing: Fixed `test --filter` being described as a ctest regex; it takes a GoogleTest filter (`source/sushicore/testing/options.py`).
- 2026-12-22 — backlog: Asked the owner in a window before a P2 or P3 entry is opened, in every harness (`source/sushicore/backlog/owner_dialog.py`).
- 2026-12-22 — backlog: Required a priority on every new entry, and a named reason for a P0 or P1 one (`source/sushicore/backlog/editor.py`).
- 2026-12-22 — cli: List `backlog`, `design` and `map` under the Records panel in every Sushi CLI (B-252).
- 2026-12-22 — checkers: Split the checkers into a pure core and a file-walking shell so their tests are small (B-194).
- 2026-12-22 — checkers: Check the shape of docs/reference/BENCHMARKS.md and its raw result links (B-248).
- 2026-12-22 — checkers: Read reference-style links and links around an image (B-187).
- 2026-12-22 — checkers: Resolve links outside `docs/` (B-183).
- 2026-12-22 — checkers: Check module READMEs in every layout (B-184).
- 2026-12-22 — checkers: Give design_status a pure status parser that check_docs_layout reuses (B-196).
- 2026-12-22 — checkers: Test SushiCore against each conformance row of the standard (B-218).
- 2026-12-22 — code: Test the scripts of the dependency graph page (B-259).
- 2026-12-22 — cmake: Fixed a build failing in a tree whose compiler launcher names a script that has moved: the tree is configured again (`source/sushicore/cmake_cache.py`).
- 2026-12-22 — docs: Refused a new `docs/agent/` folder, so a design goes to its topic (`source/sushicore/tools/documentation/check_docs_layout.py`).
- 2026-12-22 — routing: Summed the dispatch lines of commit messages beside those of report files (`source/sushicore/tools/routing/summarize_dispatches.py`).
- 2026-12-22 — map: Replaced the window's boxes with one zoomable tree of dots and lines, showing the top folders from afar and modules, folders and files as the view zooms in (`source/sushicore/map/assets/`).
- 2026-12-22 — code: Split the map page script into one file per concern (B-253).
- 2026-12-22 — hooks: Listed the backlog entries and design topics an accepted commit leaves as they were (`source/sushicore/tools/hooks/`).
- 2026-12-22 — cmake: Added `sushi_sycl_link_device_objects()`, which links a module's device code once on its own, and `SUSHI_SYCL_DEVICE_LINK_FLAGS` (`source/sushicore/cmake/SushiSyclTarget.cmake`).
- 2026-12-18 — build_gate: Fixed a build stopping when another program had the ledger or the peaks file open (`source/sushicore/build_gate.py`).
- 2026-12-17 — build_gate: Admitted compiles by the memory the running ones hold now, and forecast a unit not measured yet from the units near it (`docs/design/BUILD_THROUGHPUT/README.md`).
- 2026-12-17 — cmake: Added host-header and device-link modes, bounded device link jobs, donor PCH reuse, unity test batching, opt-in header checks and single-pass vcpkg runtime staging (`docs/design/BUILD_THROUGHPUT/README.md`).
- 2026-12-17 — build_gate: Recalibrated default peaks, wired C launcher and opt-in device caching, and added ccache provisioning (`docs/design/BUILD_THROUGHPUT/README.md`).
- 2026-12-17 — commands: Gave each tree-changing build flag a build tree of its own in `sr`, `sb`, `sa` and `st` (`docs/design/TREE_VARIANTS/README.md`).
- 2026-12-17 — tree_variants: Named a build tree by the features it is built with and gave `clean` a flag per feature (`source/sushicore/tree_variants.py`).
