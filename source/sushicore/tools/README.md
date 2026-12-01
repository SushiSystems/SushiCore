# tools

The checkers every Sushi Systems repository runs, from the installed package:
`python -m sushicore.tools check .`. Each reads the settings of the repository it checks from that
repository's `tools/settings.py` (`repo_settings.py`); a repository's own `tools/<area>/check_<what>.py`
files and its own checker tests, when it has them, run after them.

| Path | Checks | Takes |
| --- | --- | --- |
| `check_all.py` | Nothing itself; runs the eleven checkers, then the repository's own `<area>/check_<what>.py` files and the tests, and prints only what failed | Repository root |
| `checking/checker.py` | Nothing itself; runs a checker's rule table and prints findings | |
| `repo_settings.py` | Nothing itself; loads the checked repository's `tools/settings.py` | |
| `__main__.py` | Nothing itself; runs `check` or `install-hooks` | Repository root |
| `checking/ignored_paths.py` | Nothing itself; names the files and folders git ignores, which no checker reads | |
| `checking/check_sushicore_pin.py` | The sushicore requirement of the CLI's pyproject.toml: a lower bound only, so a SushiCore release forces no release of the repository | Repository root |
| `documentation/check_source_comments.py` | C++, GLSL, TypeScript and Python: license block, file header, block ceiling, `//` and `#` runs, separators, history words, `@date` | Files or folders |
| `documentation/check_docs_layout.py` | `docs/` entries, required documents, document names, work folders, status lines in the four forms, design ceiling, links under `docs/`, reachability from `docs/README.md`, READMEs under `modules/<tier>/`, archive candidates by the date in the status line, roadmap, journal, handover, milestone, priority and to-do files | Repository root |
| `documentation/check_changelog.py` | Headings and entry shape, releases kept live, length, one sentence, nesting, cited places | Repository root |
| `documentation/check_backlog.py` | The store in `docs/backlog/`, through `backlog check`: shape, IDs and the counter, paths, references here and in siblings checked out beside the repository; `--report` lists the siblings read and the entries naming one | Repository root |
| `documentation/check_design_format.py` | Design documents: the five sections in order, a status line of at most 160 characters, the phase table and its states, no commit hash, no line that dates built or merged work | Repository root |
| `documentation/design_status.py` | Nothing itself; finds the design documents and work folders and reads their status lines | |
| `documentation/check_docs_truth.py` | The manual against the source: named symbols, cited paths, example sources, history words, page length, duplicated passages, em dashes, the allow-list | Repository root, `--source` |
| `layering/check_layering.py` | Declared tiers and domains, upward includes from a module or its tests, cross-domain and unlisted same-tier includes, reaches into another module's `source/`, dependencies the build file lists, internal headers in installed ones | Repository root |
| `layering/check_package_layers.py` | SushiCore's own: the layer tables of `docs_bundle` and `provision`, the imports they forbid, and the shape of every `ui` component | Repository root |
| `provision/check_config_reads.py` | SushiCore's own: every `cfg.<name>` the `provision` package reads is declared by `ProvisionConfig` | Repository root |
| `testing/check_test_mirror.py` | `tests/` mirrors the source: one `test_<name>` file per header or source file (`<name>.test.ts` in TypeScript), no test without a unit, no folder without a counterpart, no test that includes a header under `source/`; in a Unity repository, `Assets/<Product>/Tests/` with `<Name>Tests.cs` | Repository root |
| `testing/check_test_sizes.py` | Every test names its size in its source: a `Small_`, `Medium_` or `Large_` C++ suite, a size mark on a pytest file, class or function, a `small:` TypeScript `describe` | Repository root |
| `testing/check_probes.py` | Folders named as probes or benchmarks outside `applications/probes/` and `applications/benchmarks/`, such a program using a test framework or added to the test runner, one named after another of its kind, one its README does not list | Repository root |
| `logs/check_logging.py` | Console writes outside the paths `settings.py` allows, empty `catch` and `except: pass`, C++ log calls without their module's category, a logging module without `<module>_log_category.hpp`, Python root-logger, named-logger and f-string records | Repository root |
| `licensing/write_license_block.py` | Nothing; writes the license block of `source-comments` into every tracked source file, or lists the files that lack it with `--report` | Repository root, `--project` |
| `routing/summarize_dispatches.py` | Nothing; sums the dispatch lines of every `REPORT.md` per model and effort, for `model-routing` | Repository root |
| `tests/tools/` | Unit tests for the checker rules; run `python -m pytest tests/tools` | |

`check_docs_layout.py` reads inline Markdown links, with or without a title, wrapped over a
line or in angle brackets. It does not read reference-style links or a link around an image.

`write_license_block.py` is the one tool here that writes files. It takes its licence lines
from `check_source_comments.py`, covers `.in` templates and `.inc` fragments by the file they become, `--closed` for a closed repository, `--skip GLOB` for generated
files and `--upstream PATH=LINE;LINE` for a ported file; a later run without it keeps those lines. A `--report` run that prints nothing
proves a repository's headers are in place.

`check_docs_truth.py` reads the root `README.md`, every document under `docs/` outside
`agent/`, `archive/` and the changelog, and every `README.md` under the source folders. It
looks each name up in one index of the words of those folders; `--source FOLDER`, repeatable,
replaces the default folders. A design document is exempt from the name, path and example
rules. A source example in a manual page is followed within three lines by
``Source: `<file>` `` or `Source: not compiled`, and `--report` ends with the count of the
second kind. `docs/.docs_truth_allow` holds one regular expression per line with ` # reason`
after it, for names and paths the source cannot hold.

Every checker takes `--report` and `--rule NAME`, exits 1 on findings, 0 when clean or
reporting, 2 on a bad path. Python 3.11, standard library only.

## Per-repository settings

`settings.py` holds them. `check_layering.py` does nothing until `K_TIER_ORDER` lists the
repository's tiers, lowest first. `K_DOMAIN_TIERS` names the tiers that share a rank and never
include each other. `K_MODULE_FUNCTION` names the CMake function that declares a module; when it
is set, the dependencies its `K_PUBLIC_DEPENDS` and `K_PRIVATE_DEPENDS` keywords list are checked
against the includes and are the allowed edges between modules of one tier, and a module marked
`K_INTERNAL_MARK` may not be included by an installed header. Without the function,
`K_SAME_TIER_EDGES` lists each `(includer, included)` pair of one tier. `K_CLOSED` makes
`check_source_comments.py` expect the closed licence lines, and the same checker reports a licence
block whose project row names a project other than `K_LICENSE_PROJECT`, or the repository's root
folder when that is unset, compared without case. `check_docs_truth.py` takes a
repository's macro prefixes from the source unless `K_MACRO_PREFIXES` names them.

Every other `K_` constant sits at the top of its checker and is the same in every repository.
`K_LINE_CEILINGS` in `check_docs_truth.py` is compared by a test with the table in the
`documentation` skill.
