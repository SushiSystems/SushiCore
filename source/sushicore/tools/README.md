# tools

The checkers every Sushi Systems repository runs, from the installed package:
`python -m sushicore.tools check .`. Each reads the settings of the repository it checks from that
repository's `tools/settings.py` (`repo_settings.py`); a repository's own `tools/<area>/check_<what>.py`
files and its own checker tests, when it has them, run after them.

| Path | Checks | Takes |
| --- | --- | --- |
| `check_all.py` | Nothing itself; runs every checker in `K_CHECKERS`, then the repository's own `<area>/check_<what>.py` files and the tests, and prints only what failed and the notes | Repository root |
| `checking/checker.py` | Nothing itself; runs a checker's rule table and prints findings | |
| `repo_settings.py` | Nothing itself; loads the checked repository's `tools/settings.py` | |
| `__main__.py` | Nothing itself; runs `check` or `install-hooks` | Repository root |
| `hooks/commit_msg.py` | A commit's subject, pages and tests trailer; then lists the backlog entries and design topics an accepted commit leaves as they were | Message file |
| `hooks/record_reminder.py` | Nothing itself; names the backlog entries and design topics that changed files touch and the change has not updated | |
| `checking/ignored_paths.py` | Nothing itself; names the files and folders git ignores, which no checker reads | |
| `checking/run_suite.py` | Nothing itself; runs the `unittest` files of a folder side by side and prints the failed ones; a file name under which no test ran fails | Test folder |
| `checking/check_sushicore_pin.py` | The sushicore requirement of the CLI's pyproject.toml: a lower bound only, so a SushiCore release forces no release of the repository, and not above the release the constraints file of CI fixes | Repository root |
| `documentation/check_source_comments.py` | C++, GLSL, TypeScript and Python: license block, file header, block ceiling, `//` and `#` runs, separators, history words, `@date` | Files or folders |
| `documentation/check_docs_layout.py` | `docs/` entries, required documents, document names, work folders, none opened under `docs/agent/` after 2026-12-22, status lines in the four forms, design ceiling, links under `docs/`, in the root README and in module pages, reachability from `docs/README.md`, the page of each module (`README.md` under `modules/<tier>/`, the root `README.md` of a repository with one module, `SKILL.md` in a skills folder), roadmap, journal, handover, milestone, priority and to-do files; `--report` also lists the archive candidates by the date in the status line, which fail nothing | Repository root |
| `documentation/check_benchmark_page.py` | The order of the sections of a repository's benchmark page | Repository root, `--rule` |
| `documentation/check_changelog.py` | Headings and entry shape, releases kept live, length, one sentence, nesting, cited places | Repository root |
| `documentation/check_backlog.py` | The store in `docs/backlog/`, through `backlog check`: shape, IDs and the counter, paths, references here and in siblings checked out beside the repository; `--report` counts the findings per rule and exits 0 | Repository root |
| `documentation/check_design_format.py` | Design documents: the six sections in order, a status line of at most 160 characters, the phase table, its ids 1, 2, 3 and its states, no commit hash, no line that dates built or merged work | Repository root |
| `documentation/design_status.py` | Nothing itself; finds the design documents and work folders and reads their status lines | |
| `documentation/check_docs_truth.py` | The manual against the source: named symbols, cited paths, example sources, history words, page length, duplicated passages, em dashes, the allow-list | Repository root, `--source` |
| `layering/check_layering.py` | Declared tiers and domains, upward includes from a module or its tests, cross-domain and unlisted same-tier includes, reaches into another module's `source/`, dependencies the build file lists, internal headers in installed ones | Repository root |
| `layering/check_module_graph.py` | Modules or headers that include each other in a circle, an include of a header another module keeps private, and an entry of the repository's `accepted_findings.toml` that is wrong or matches nothing any more; the rules are in the [map](../map/README.md#in-the-shared-check) |
| `layering/check_umbrella.py` | The umbrella-header rule: no module header, source or test includes an umbrella, an umbrella holds no excluded header and no other umbrella, and every public header that is not excluded is in at least one umbrella; nothing while no umbrella is listed | Repository root |
| `layering/check_package_layers.py` | SushiCore's own: the layer tables of the packages in `K_LAYERED`, the imports they forbid, and the shape of every `ui` component | Repository root |
| `provision/check_config_reads.py` | SushiCore's own: every `cfg.<name>` the `provision` package reads is declared by `ProvisionConfig` | Repository root |
| `naming/check_acronyms.py` | Declared names of Python, C++, CMake, Rust, TypeScript and C# that spell an acronym as a word, such as `BodyId` for `BodyID` | Repository root |
| `naming/acronym_table.py` | Nothing itself; lists the acronyms held to capitals, and those left alone because they are also words | |
| `naming/declared_names.py` | Nothing itself; finds the names a file declares | |
| `naming/speller.py` | Nothing itself; finds the words of a name that spell an acronym in mixed case | |
| `testing/check_test_mirror.py` | `tests/` mirrors the source: no test file without its header or source file, no folder without a counterpart, no test that includes a header under `source/`. A unit without a test file is no finding: `testing` says which promises need one. A Rust crate in `src/` tests its units in the file, and the `integration` folder of its tests is free of the mirror; in a Unity repository, `Assets/<Product>/Tests/` holds `<Name>Tests.cs` | Repository root |
| `testing/check_test_sizes.py` | Every test names its size in its source: a `Small_`, `Medium_` or `Large_` C++ suite, a size mark on a pytest file, class or function, a `small:` TypeScript `describe` | Repository root |
| `testing/check_probes.py` | Folders named as probes or benchmarks outside `applications/probes/` and `applications/benchmarks/`, such a program using a test framework or added to the test runner, one named after another of its kind, one its README does not list | Repository root |
| `testing/weakened_tests.py` | Nothing itself; lists the cases a change removes, the assertions a case loses and the new skips, which the commit-msg hook prints for a `fix` or a `feat` | |
| `documentation/check_agent_files.py` | `AGENTS.md` and `CLAUDE.md`: size, the place and the three reason fields of each trap, no skill map, no long block of source, no section twice; prints the traps of a file above 80% of its limit by age. A repository is held to it once its `AGENTS.md` has a `Packs:` line, and gets a note before that | Repository root |
| `security/check_secrets.py` | Private keys, and tokens with their issuer's own prefix, in every file git does not ignore, vendored folders apart | Repository root |
| `duplication/check_duplication.py` | Nothing it fails; prints the runs of 100 tokens or more that lines changed since the remote's last commit share with another place, at most ten, found by `clones.py` | Repository root |
| `logs/check_logging.py` | Console writes outside the paths `settings.py` allows, empty `catch` and `except: pass`, C++ log calls without their module's category, a logging module without `<module>_log_category.hpp`, Python root-logger, named-logger and f-string records | Repository root |
| `licensing/write_license_block.py` | Nothing; writes the license block of `source-comments` into every tracked source file, or lists the files that lack it with `--report` | Repository root, `--project` |
| `routing/summarize_dispatches.py` | Nothing; sums the dispatch lines of the commit messages and of every `REPORT.md` per model and effort, for `model-routing` | Repository root |
| `unlinked/check_unlinked.py` | Reports, in one pass, unlinked files, docs pages, unincluded C++ headers and unused module-private Python definitions (`rule_unlinked_file`, `rule_unlinked_doc`, `rule_unlinked_cpp_header`, `rule_unused_python_private`); `--rule NAME` runs one; `--report` also lists C++ headers only tests include. Files under a `third_party`, `thirdparty`, `third-party`, `vendor` or `external` folder (any case, any depth), `CLAUDE.md`, `AGENTS.md`, Astro and Next.js `pages/` files and `public/` files beside a `package.json` and every file of a Unity project are never reported; `tools/known_findings.toml` is not read as a reference | Repository root |
| `tests/tools/` | Unit tests for the checker rules; run `python -m pytest tests/tools` | |

`check_docs_layout.py` reads inline Markdown links, with or without a title, wrapped over a
line or in angle brackets, links around an image, and reference definitions that a link uses.
Paths cited in backticks are `check_docs_truth.py`'s.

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

A finding of a checker's `advice` table is a note: it is printed as `note: ...`, by `check` too, and
fails nothing. A rule goes there when it can be wrong about a line.

Every checker takes `--report` and `--rule NAME`, exits 1 on findings, 0 when clean or
reporting, 2 on a bad path. A rule in a checker's `reports` table reads the date: it runs only under
`--report`, which prints its findings, and never fails. Python 3.11, standard library only.

## Per-repository settings

A repository's `tools/settings.py` holds them, and `repo_settings.py` loads it. The table lists
every key the package reads. A key with no default is imported by name, so a checker that reads
it fails to load when the file leaves it out.

| Key | Default | Read by | Means |
| --- | --- | --- | --- |
| `K_TIER_ORDER` | none | `check_layering.py` | The tiers, lowest first; the checker does nothing while it is empty |
| `K_DOMAIN_TIERS` | none | `check_layering.py` | The tiers that share a rank and never include each other |
| `K_MODULE_FUNCTION` | none | `check_layering.py` | The CMake function that declares a module; when set, the dependencies its keywords list are checked against the includes and are the allowed edges between modules of one tier |
| `K_PUBLIC_DEPENDS`, `K_PRIVATE_DEPENDS` | none | `check_layering.py` | The keywords of that function that list a module's public and private dependencies |
| `K_PRIVATE_DEPENDS_ALSO` | none | `check_layering.py` | Further keywords read as private dependencies |
| `K_INTERNAL_MARK` | none | `check_layering.py` | The word in a module's declaring call that marks it internal; an installed header may not include it |
| `K_SAME_TIER_EDGES` | none | `check_layering.py` | Without the function, each allowed `(includer, included)` pair of one tier |
| `K_INCLUDE_DOORS` | `()` | `check_layering.py` | Pairs of an include prefix and the path prefixes whose files alone may include it |
| `K_FOREIGN_INCLUDE_ROOTS` | `{}` | `check_layering.py` | An include root outside the modules, such as `Runtime`, mapped to the module that owns it |
| `K_FOREIGN_INCLUDE_PROVIDERS` | `{}` | `check_layering.py` | An external target mapped to the foreign root it provides; a module that links it needs no edge to the owner |
| `K_UMBRELLA_HEADERS` | `()` | `check_umbrella.py` | The root-relative paths of the repository's own umbrella headers; empty means the checker passes without reading anything |
| `K_UMBRELLA_INCLUDE_NAMES` | `()` | `check_umbrella.py` | The include spellings of every umbrella, the repository's own and lower repositories'; matched against `<...>` and `"..."` includes |
| `K_UMBRELLA_USERS` | `()` | `check_umbrella.py` | Root-relative globs of the files that may include an umbrella: examples, the package consumer test, the umbrella's own compile test |
| `K_UMBRELLA_SCANNED` | `modules/**/*.hpp`, `modules/**/*.cpp`, `tests/**/*.cpp`, `tests/**/*.hpp` | `check_umbrella.py` | Root-relative globs of the files that may not include an umbrella unless `K_UMBRELLA_USERS` matches them |
| `K_UMBRELLA_PUBLIC` | `()` | `check_umbrella.py` | Root-relative globs of the public headers; an include is matched to one by the part of its path after `/include/` |
| `K_UMBRELLA_EXCLUDED` | `()` | `check_umbrella.py` | Root-relative globs of the public headers an umbrella must not hold and need not hold, such as one that launches a device kernel |
| `K_AGNOSTIC_PATHS` | `()` | `check_agnostic.py` | The folders that must name no product, company tool, identity or machine path; none set means nothing is checked |
| `K_AGNOSTIC_TERMS` | `""` | `check_agnostic.py` | The file that lists those names |
| `K_TECHNOLOGY_EXEMPT` | `()` | `check_agnostic.py` | The folders exempt from the technology rules |
| `K_MACRO_PREFIXES` | none | `check_docs_truth.py` | The macro prefixes of the repository; empty means they are read from the source |
| `K_ACRONYMS` | `()` | `check_acronyms.py` | The repository's own acronyms, beside the shared table |
| `K_ACRONYM_ALLOWED_NAMES` | `()` | `check_acronyms.py` | Names that keep their spelling, such as a field of an outside service |
| `K_ACRONYM_SKIPPED_PATHS` | `()` | `check_acronyms.py` | Paths the checker does not read |
| `K_LOG_PREFIX` | none | `check_logging.py` | The prefix of the C++ log macros, `<prefix>_LOG_<LEVEL>`; empty turns the log-call rules off |
| `K_CONSOLE_PATHS` | none | `check_logging.py` | The files and folders allowed to write to the console |
| `K_LOGGER_MACRO_PREFIX`, `K_LOGGER_NAMESPACE`, `K_LOGGER_C_PREFIX` | `""` | `check_logging.py` | The macro prefix, the C++ namespace and the C prefix of the shared logger |
| `K_CLOSED` | `False` | `check_source_comments.py`, `write_license_block.py`, `check_unlinked.py` | The repository is closed; `check_unlinked.py` then checks the headers under `modules/` too and takes the closed licence lines |
| `K_LICENSE_HOLDER` | `""` | `check_source_comments.py`, `write_license_block.py` | The holder in the copyright row; empty turns the licence rules off |
| `K_LICENSE_COMPANY` | `""` | `check_source_comments.py` | The company name that only the repository's own licence rows may hold |
| `K_LICENSE_SITE` | `""` | `check_source_comments.py`, `write_license_block.py` | The licence's site, the address a block may give beside the project's own |
| `K_LICENSE_PROJECT` | the git root folder's name | `check_source_comments.py`, `write_license_block.py` | The project the block's project row names, compared without case |
| `K_LICENSE_OPEN_LINES`, `K_LICENSE_CLOSED_LINES` | `()` | `check_source_comments.py`, `write_license_block.py` | The licence rows of the `#` form, open and closed |
| `K_LICENSE_OPEN_BOX_LINES`, `K_LICENSE_CLOSED_BOX_LINES` | `()` | `check_source_comments.py`, `write_license_block.py` | The licence rows of the boxed form, open and closed |
| `K_LICENSE_FILE_LINES` | `{}` | `check_source_comments.py`, `write_license_block.py` | The licence rows of a file under another licence than the repository's, by its path from the root |
| `K_DESIGN_TOPICS` | `False` | `check_design_topics.py` | The repository keeps design topics, each with a glossary entry and a row in the topic map |
| `K_FOLDER_CEILING` | `0` | `check_design_topics.py` | The most entries `docs/design/` and `docs/agent/` may hold; `0` is no ceiling |
| `K_ARCHIVE_UNTRACKED` | `False` | `check_design_topics.py` | The repository does not track `docs/archive/`, so no line may cite it |
| `K_CLOSED_GRACE_DAYS` | `90` | `check_docs_layout.py` | The days a closed work folder or design stays before `--report` lists it as an archive candidate |
| `K_DOCS_FOLLOW_SINCE` | `""` | `docs_follow.py` | The commit after which a commit that changes a described file must update the page or say why not; empty is off |
| `K_DOCS_FOLLOW_IGNORED` | `docs/agent`, `docs/design`, `docs/backlog`, `docs/archive`, `third_party` | `docs_follow.py` | The folders whose pages are not followed |
| `K_MODULE_MANIFEST` | `""` | `check_module_install.py` | The module manifest; with none set and no CLI package the repository is not a module |
| `K_MODULE_DEPENDENCY_FILE` | `""` | `check_module_install.py` | The module's dependency declaration |
| `K_MODULE_INSTALL_PAGE` | `docs/getting_started/INSTALL.md` | `check_module_install.py` | The page that holds the install headings |
| `K_MODULE_HEADINGS` | `("## Standalone",)` | `check_module_install.py` | The headings the install page carries |
| `K_MODULE_WORKSPACE_READ` | `""` | `check_module_install.py` | The pattern of a line that reads the workspace tool's state, which code and build files may not hold |
| `K_TOOLING_PACKAGE` | `""` | `tooling_bridge.py` | The package whose `backlog` and `design` modules hold those rules; empty means the rules cannot run |
| `K_TOOLING_MINIMUM_VERSION` | `""` | `tooling_bridge.py`, `check_sushicore_pin.py` | The lowest release of that package; it equals the lower bound the CLI's pin sets |
| `K_TOOLING_SIBLING_SOURCE` | `""` | `tooling_bridge.py` | The source folder of a checkout beside the repository, used when the package is not installed |
| `K_BACKLOG_ID_PATTERN` | `(?:B\|RW\|KI)-[0-9]+` | `known_findings.py` | The pattern of the backlog ID a known finding names; reading backlog rows uses the fixed shape in `commits/backlog_ids.py` |
| `K_TESTS_LINE` | `False` | `tests_trailer.py` | A `fix` or `feat` commit stages a test or carries a `Tests:` line |
| `K_CI_CHECK_COMMAND` | `python -m sushicore.tools check` | `check_workflows.py` | The command some job of every workflow runs, unless the workflow calls one of the repository's own |
| `K_CI_PLATFORMS` | `("ubuntu", "windows")` | `check_workflows.py` | The runner label prefixes; for each, a job that runs the check command runs on a label that starts with it |
| `K_EXTRA_TEST_FOLDERS` | `()` | `check_all.py` | Folders of `unittest` cases run beside the repository's own checker tests |
| `K_PACKAGE_CHECKERS` | `()` | `check_all.py` | The package checkers the repository runs beside the shared list |
| `K_TEST_VALUE_SINCE` | `""` | `check_test_value.py` | The commit after which a written or edited test case is judged; empty is off |
| `K_SMALL_FORBIDDEN_EXTRA` | `()` | `check_test_value.py` | Patterns a small test may not hold, beside the shared ones |
| `K_TEST_ADDITIONS_SINCE` | `""` | `added_tests.py` | The revision before the first commit whose added tests are listed |
| `K_TEST_PROGRAM_PATTERN` | `add_test_program` or `add_executable` at a line start | `added_tests.py` | The pattern of a line that adds a test program |
| `K_UNLINKED_ROOTS` | `()` | `check_unlinked.py` | Extra root-relative glob patterns treated as entry points by the unlinked checker |

Every other `K_` constant sits at the top of its checker and is the same in every repository.
`K_LINE_CEILINGS` in `check_docs_truth.py` is compared by a test with the table in the
`documentation` skill.
