# Agent instructions

Standard: sushiskills
Company layer: sushisystems

SushiCore is the Python package behind the command lines of the Sushi stack: workspace resolution,
layered configuration, the console, the CMake driver and dependency provisioning. It has no program of
its own beyond the five modules it runs with `python -m`: `sushicore.backlog`, `sushicore.design`,
`sushicore.docs_bundle`, `sushicore.release_train` and `sushicore.tools`.

Load `sushiskills` and `sushisystems-specific` before working here; the first names the skill each
task needs, the second the Sushi skill loaded beside it. This repository follows
`python-code-style`, `testing`, `documentation`, `backlog`, `design`, `commits` and `source-comments`.

## Commands

```
python -m pytest                          the tests; small and medium run anywhere
python -m sushicore.tools check .         every checker and the repository's own tests
python -m sushicore.backlog next          what to do next
python -m sushicore.design owner <path>   which design topic owns a path
python -m sushicore.tools install-hooks . once per clone, so git judges each commit message
```

A build tool of another repository is never run from here; a repository is built through its own
command line.

## Folders

| Path | Holds |
| --- | --- |
| `source/sushicore/` | The package; `provision/` is the dependency provisioning, `backlog/`, `design/` and `docs_bundle/` are the documentation tools |
| `tests/` | A tree that mirrors the source, one test file per source file |
| `source/sushicore/tools/` | The checkers every Sushi repository runs, `python -m sushicore.tools`; `layering/check_package_layers.py` holds the layer table of each package |
| `tools/` | This repository's settings, known findings and git hooks for those checkers |
| `docs/` | The manual, the backlog, the design topics, and the older work folders and archive |

The layout is the single-package Python layout of `python-code-style`: `pyproject.toml` at the root, the package
under `source/` and the tests in `tests/`. The package supports Python 3.11 and later, and the tests run on 3.11.

Every public name the manual describes is changed with its page in the same commit.

<!-- agent-block:begin -->
## Backlog and design

1. Session start, when the owner gave no task: `python -m sushicore.backlog next`. Take what it gives. A task
   from the owner comes first.
2. What the change opens up in its own code is part of the change: finish it. Only what it cannot
   finish, a ruling of the owner's, a fault elsewhere or a defect in code it does not touch, takes
   `python -m sushicore.backlog add issue ...` or `add work ...`: `P0` or `P1` with `--because`; `P2` or `P3`
   only when the owner allows it in the window the command opens.
3. Before changing a module: `python -m sushicore.design owner <path>`, and `python -m sushicore.backlog here <path>` for
   the open entries on it.
4. Finishing: `python -m sushicore.backlog close <ID>`, and the changelog line it prints. A commit needs no
   entry and does not wait on it.
5. Once per clone: `python -m sushicore.tools install-hooks .`.

State is read with these commands. It is never read from a markdown file or the git log.

## Skills

Load `sushiskills` and `sushisystems-specific` before any work. Then load every skill the row of
the task names, before the work; nothing else needs to be read to find them. A task touches
several rows: the change itself, and then its tests, a page that describes it, and
its commit message. Load the skills of every row its steps reach, not only the first. Each is loaded by
its name: a harness with a skill tool calls it, and any other opens `<name>/SKILL.md` in its skill
folder, `~/.claude/skills` or `~/.agents/skills`.

| Task touches | Load |
| --- | --- |
| Prose of any kind, in English or Turkish | `humanizer` |
| Website, pitch, product or social copy for outsiders | `marketing-copy`, `sushisystems-licence` |
| Where a file or folder goes | `repository-layout` |
| C++ formatting, naming, class shape, errors | `cpp-code-style` |
| Python layout, formatting, naming, class shape | `python-code-style` |
| TypeScript layout, brace symmetry, naming, class shape | `typescript-code-style` |
| Rust layout, formatting, naming, type shape | `rust-code-style` |
| Doxygen headers and comments in source | `source-comments`, `sushisystems-licence` |
| Log calls, categories, levels | `logging`, `sushisystems-logging` |
| Any file under `docs/` or a module README, or a name, path or command a page describes | `documentation` |
| What is left or next, a defect found, work finished | `backlog`, `sushisystems-tooling` |
| What a module is meant to be, who owns it, a decision made, a phase moving | `design`, `sushisystems-tooling` |
| More than one agent on one piece of work | `multi-agent-work` |
| Which model and effort a session or a dispatch runs on | `model-routing` |
| A commit message or pull request | `commits` |
| A version number, a tag, a release | `versioning-and-release`, `sushisystems-tooling` |
| The checkers under `tools/` | `project-tools`, `sushisystems-tooling` |
| Tests a change must carry, bug fix order, determinism, goldens | `testing`, `sushisystems-testing` |
| Adding, vendoring or upgrading a third-party library | `dependencies`, `sushisystems-dependencies` |
| Changing or removing a public surface, cross-repository upgrades | `api-stability`, `sushisystems-dependencies` |
| How a module is obtained, set up and recognised, with or without its workspace tool | `module-install`, `sushisystems-module-install` |
| Optimising, benchmarks, perf claims | `performance` |
| A bug, a crash, a wrong value | `debugging` |
| A persistent file format | `file-formats` |
| Branches, pushing, conflicts | `git-workflow` |
| A file, page, function or setting nothing references, or a stale count or path | `unlinked-cleanup` |
| CI workflows and CI failures | `continuous-integration`, `sushisystems-testing` |
| Windows and Linux differences, exports, paths | `platform-portability` |
| Build configurations and trees, compile and link speed, build memory | `build-throughput`, `sushisystems-tooling` |
| Code that runs on an accelerator: device builds, kernels, software test devices | `gpu-development` |
| A Unity project's tree, assemblies, scenes and C# names | `unity-project-layout` |
| Scratch files, temp output, copies, downloads, anything that writes to disk | `storage-discipline` |
<!-- agent-block:end -->
