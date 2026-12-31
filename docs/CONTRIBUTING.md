# Contributing

**Describes:** `source/sushicore/tools/check_all.py`, `tools/hooks`

SushiCore follows the Sushi Systems skills: `documentation`, `source-comments`,
`python-code-style`, `testing`, `commits`, `api-stability`, `versioning-and-release` and
`project-tools`. This page says what they mean here and does not restate them.

## How a change lands

1. The CLIs of ten repositories import this package. A public name that changes or goes away breaks them, so read
   `api-stability` first and say what breaks in the changelog entry.
2. Write the test with the change. `tests/` mirrors the package: `tests/provision/` covers
   `sushicore/provision/`, `tests/ui/` covers `sushicore/ui/`.
3. Update what the change made false, in the same commit: the module README, the manual page and
   the design document's status line. A backlog entry is closed through the `backlog` commands once
   its work is done, apart from any commit.
4. Add one line under `## Unreleased` in [the changelog](reference/CHANGELOG.md).
5. Run the checks below.

## What a change must carry

| The change | Carries |
| --- | --- |
| Adds, renames or removes a public name | A changelog entry that names it, and the row in [the architecture overview](architecture/OVERVIEW.md) |
| Touches `sushicore/provision`, `sushicore/ui` or `sushicore/help` | That module's `README.md` |
| Adds a `[cli]` key or an environment variable | [Configuration](reference/CONFIGURATION.md) |
| Adds or changes a JSON event | [JSON events](reference/JSON_EVENTS.md); the keys are a contract with the desktop application |
| Changes a field of `bundle.json` or a key of `docs/publish.toml` | [Documentation bundle](reference/DOCS_BUNDLE.md) and `K_SCHEMA_VERSION`; the documentation site reads both |
| Finishes a phase of a design | The status line of the document under `docs/design/` and the row in [the design map](design/README.md) |
| Fixes a recorded defect | Its entry closed with `python -m sushicore.backlog close <ID>` once the fix is in; the commit names no entry |
| Introduces a word a reader has to learn | [The glossary](reference/GLOSSARY.md) |

## Checks

```bash
python -m sushicore.tools check .
python -m pytest -q
python -m sushicore.tools.documentation.check_docs_layout .
python -m sushicore.tools.documentation.check_changelog .
python -m sushicore.tools.documentation.check_source_comments .
python -m pytest tests/tools
```

The checkers run through `python -m sushicore.tools check .` and in CI. The one git hook is
`commit-msg`, which judges a commit's subject and the pages that follow its change, then lists the backlog entries and design topics an accepted commit leaves as they were;
`python -m sushicore.tools install-hooks .` installs it once per clone. A rule whose result
changes with the date, the backlog's age limits and the grace of closed work, is reported and fails
nothing: `python -m sushicore.backlog check --report` and `check_docs_layout.py --report` print them.

A line that opens with `note:` comes from a rule that can be wrong, and fails nothing. Read it before
you commit: it may name code the change copied.

`check_changelog.py`, `check_docs_layout.py` and `check_source_comments.py` print nothing when the
repository is clean, and a change adds no finding to them. A claim that a check passed carries the
command and its output.

Every test carries exactly one size: `small`, `medium` or `large`, set by a module-level
`pytestmark`, or by a mark on each test where a file holds two sizes. A test that takes `tmp_path`
writes to the disk and is not `small`. `tests/conftest.py` fails collection for a test that breaks
either rule and stops a test that outlives its size's timeout of 1, 10 or 120 seconds. A stage runs a size with
`python -m pytest -m small`. A quarantined test also carries `quarantined`.

The scripts of the two HTML pages are tested with Node's own test runner, without any npm package:
the dependency map's in `tests/map/test_map_page/test_<script>.js`, run by
`tests/map/test_map_page.py`, and the hardware report's in
`tests/hardware_report/analyse/test_report_page/`, run by the `test_report_page.py` beside it. Both
load a page's scripts with `tests/support/page_loader.js`. The suite needs Node.js 24 on `PATH`.

This repository has no CLI and nothing to compile. A change here is never proved by running a
sibling repository's build.

## Agent work

What an agent will build and why goes into its design topic, `docs/design/<TOPIC>/`, from the first
draft. Its plan stays in the session's scratch folder, its report is its reply, and what is left is a
backlog entry. No folder is opened under `docs/agent/`; one that is still open moves its design into
the topic when its work closes, and is deleted.

## Releases

The version is the `version` field of `pyproject.toml`. It changes in a commit of its own,
`chore(release): vX.Y.Z`, and that commit gets the annotated tag `vX.Y.Z`; pushing the tag
publishes to PyPI. At a release the `## Unreleased` section is renamed to the tag and its date,
and every older release section is deleted; the tag of its release holds it.

## Contributions from outside

Contributions from outside Sushi Systems are not accepted yet.
