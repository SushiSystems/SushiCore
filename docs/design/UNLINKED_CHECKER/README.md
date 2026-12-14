# Unlinked checker

**Status:** Open — phase 1 verified, phase 2 built
**About:** One pass over the tracked files that reports unlinked files, docs pages, orphan Unity `.meta` files, unincluded C++ headers and unused module-private Python definitions
**Modules:** `source/sushicore/tools/unlinked`

## Problem

Unused internal files, orphan documentation pages, dangling Unity `.meta` files and dead module-private Python helpers accumulate across Sushi repositories. Checking for them by hand requires repeated searches per candidate. Compiler-backed dead-code tools (clangd, IWYU, TypeScript compiler API) require a build or a full AST for every translation unit, which violates the checker contract (no builds, stdlib only) and uses high CPU and memory. Naive text-matching tools emit false positives on public APIs, CMake globs, dynamic imports, Unity GUID references and framework entry routes.

## Solution

Run one streaming pass over tracked text files to build a 2-state inverted token index (`seen_in: dict[str, int]`), discarding each file's body immediately after scanning. Report an item only under a closed-world proof that no other file references it by path, filename, stem, alias, GUID or build glob.

### Decisions

- **Ambiguous means used.** A missed dead item costs less than a reported live one. Anything ambiguous (C++ macros and symbols, public Python symbols, binary Unity scenes, unresolved CMake variable globs) is treated as used.
- **2-state token map.** `seen_in[token]` stores `file_id` on first sight and `-1` once seen in two or more distinct files. Memory stays $O(\text{unique tokens})$ with no per-token set allocations.
- **No comment or string stripping.** Keeping strings and comments in the token index ensures string-table registrations, dynamic `importlib` names, Markdown links, CMake paths and Unity GUIDs register as references.
- **Chunked streaming.** Files larger than 256 KB stream in 64 KB chunks with 128-byte overlap so token boundaries stay intact and peak memory stays flat.
- **One adapter per stack.** Stack-specific roots, aliases and glob extractors implement `EcosystemAdapter` under `source/sushicore/tools/unlinked/adapters/`. An adapter adds roots, aliases and globs without editing the scanner. A stack that needs its own rule still edits `scanner.py`, `model.py` and `proof.py`: the C++ include tracking and the C++ and Unity proofs live there, and `extract_python_privates` sits on every adapter.
- **History never keeps code alive.** Archived folders, agent work folders, backlog stores, design topics, `CHANGELOG.md` and `tools/known_findings.toml` are skipped when building `seen_in`, so a historical mention or an excused path does not hide a dead file.
- **Vendored folders.** `vendored.py` owns the folder names `third_party`, `thirdparty`, `third-party`, `vendor` and `external`. A file with one of them as a directory segment, at any depth and in any case (`Assets/ThirdParty/`), is a root and its text is not scanned.
- **Agent instruction files.** `CLAUDE.md` and `AGENTS.md` in any folder are roots, because a harness loads them by name.
- **JS/TS file-based routing.** A file under a `pages/` folder is a root when a folder from the `pages/` parent up to the nearest `package.json` folder holds an `astro.config.*` or `next.config.*` file. A file under a `public/` folder is a root when the folder beside it holds a `package.json` or such a config.
- **Unity metas of untracked targets.** `rule_orphan_unity_meta` skips a `.meta` file whose target exists on disk, so a git-ignored `X.unitypackage` does not make `X.unitypackage.meta` an orphan.
- **C++ include-graph rules.** During the same single pass, `#include` basenames from non-umbrella C++ files populate production and test includer sets. `rule_unlinked_cpp_header` flags closed-scope headers (`source/`, `detail/`, and `modules/` in `K_CLOSED` repositories) with zero external production or test includers (ignoring the paired `.cpp` stem). `report_unwired_cpp_header` reports non-test-double `modules/` headers included only by tests and never by production code.
- **Python private symbols only.** `rule_unused_python_private` checks top-level `_name` definitions (excluding dunders) with zero decorators in files without `globals()`, `locals()`, `vars()`, `eval()`, `exec()` or `__all__` naming them, proving zero external occurrences and zero internal AST loads, attribute reads or string references.

## Literature review

- **Knip** (JS/TS whole-project dead-code analyzer) uses a single-pass graph over framework entry-point plugins so each file is read once. Taken: one-pass architecture and framework entry-point adapters. Rejected: full AST parsing and third-party compiler dependencies.
- **Vulture** (Python AST dead-code finder) uses `ast` visits with confidence scores because dynamic features produce false positives. Taken: stdlib `ast.parse` for Python definitions and loads. Rejected: probabilistic confidence reporting on public symbols; this checker reports only provably unused module-private definitions.
- **Include-what-you-use / clangd include-cleaner** require `compile_commands.json` and a Clang parse per translation unit. Rejected: violates the no-build, stdlib-only checker contract and the low-CPU requirement.

## Design

### Package layers

`source/sushicore/tools/unlinked` is a layered package; each layer imports only the ones below it:

| Layer | Module | Role |
| --- | --- | --- |
| 0 | `model` | Frozen value types (`FileEntry`, `PythonPrivateDef`, `RepoIndex`) |
| 0 | `protocols` | The `Protocol` interfaces `FileSource` and `EcosystemAdapter` |
| 0 | `vendored` | The vendored folder names and the path match against them |
| 1 | `git_source` | `GitFileSource` using `git ls-files -z`, binary skip and chunked reads |
| 1 | `scanner` | Builds `RepoIndex` in one pass from a `FileSource` and the adapters |
| 2 | `adapters` | Grouped subpackage: `universal`, `cmake_cpp`, `python`, `js_ts`, `unity_cs`, `rust` |
| 3 | `proof` | Pure predicates deciding whether a file, doc, `.meta` or private Python symbol is provably unused |
| 4 | `check_unlinked` | `Checker[RepoIndex]` entry point with `rule_unlinked_file`, `rule_unlinked_doc`, `rule_orphan_unity_meta`, `rule_unlinked_cpp_header` and `rule_unused_python_private`, and the report `report_unwired_cpp_header` |

### Settings

A repository may declare `K_UNLINKED_ROOTS: tuple[str, ...] = ()` in `tools/settings.py` to add repo-specific entry-point globs. Standard `tools/known_findings.toml` applies unchanged.

### Set aside

- C++ symbol-level dead-code detection: requires preprocessor expansion and overload resolution; regex produces false positives.
- Multi-file dead-cycle detection: requires exact import/include edge resolution per language; deferred until a later phase if needed.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | Implement `source/sushicore/tools/unlinked/`, unit tests and whole-stack dry run across Sushi repositories with zero false positives | verified |
| 2 | Register `unlinked/check_unlinked.py` in `K_CHECKERS` and pass `python -m sushicore.tools check .` in SushiCore | built |

## Open questions

None.
