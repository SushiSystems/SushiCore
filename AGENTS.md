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
python -m sushicore.tools install-hooks . once per clone, so git runs the checks before a commit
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
| `docs/` | The manual, the backlog, the design topics and the work folders |

The layout is the single-package Python layout of `python-code-style`: `pyproject.toml` at the root, the package
under `source/` and the tests in `tests/`. The package supports Python 3.11 and later, and the tests run on 3.11.

Every public name the manual describes is changed with its page in the same commit.

<!-- agent-block:begin -->
## Backlog and design

1. Session start, when the owner gave no task: `python -m sushicore.backlog next`. Take what it gives. A task
   from the owner comes first.
2. A defect or limitation turns up: `python -m sushicore.backlog add issue ...` or `python -m sushicore.backlog add work ...`
   at once.
3. Before changing a module: `python -m sushicore.design owner <path>`, and `python -m sushicore.backlog here <path>` for
   the open entries on it.
4. Finishing: `python -m sushicore.backlog close <ID>` in the same commit, and the changelog line it prints.
   The commit message ends with `Backlog: <ID>`, or `Backlog: none (<reason>)`; an open entry on a
   changed file is closed or named there.
5. Once per clone: `python -m sushicore.tools install-hooks .`.

State is read with these commands. It is never read from a markdown file or the git log.

## Skills

Load `sushiskills` and `sushisystems-specific` before any work. With each doctrine skill a task
loads, load the Sushi skill that `sushisystems-specific` names beside it.
<!-- agent-block:end -->
