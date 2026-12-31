# Commit gate

**Status:** Open — phases 1, 2, 5, 7 to be verified
**About:** What the commit-msg hook judges in a commit, and what is left to the check command and CI
**Modules:** `source/sushicore/tools/hooks`, `source/sushicore/tools/checking`

## Problem

A Sushi repository installed two git hooks from `tools/hooks/`. `pre-commit` ran
`python -m sushicore.tools.hooks.pre_commit`, which ran `sushicore.tools.check_all --skip-history` over
every file the index held. `commit-msg` runs `sushicore.tools.hooks.commit_msg`, which judges the
subject, the pages that follow the change and the tests trailer. The pre-commit hook judged the
tree, not the change, and three failures followed from that.

1. Any finding anywhere refuses every commit. The backlog check fails on a P1 entry older than 14
   days (`K_AGE_LIMITS` in `source/sushicore/backlog/order.py`), so a tree that passed yesterday
   fails today with no commit in between. A stale export macro in a module nobody touched refuses
   a commit to `docs/`. Agents lowered backlog priorities to get commits through, which corrupts
   the backlog to satisfy the gate.
2. A commit cannot hold part of a change. The hook checks the staged tree, so a docs commit whose
   pages cite code not staged yet fails the citation and design checkers. The way out was one
   commit of 2,600 files, which is the opposite of logical commits.
3. Each attempt took 3 to 5 minutes (observed by the owner on 2026-12-10, not measured here). From
   reading the code: `check_all` starts one Python process per checker, 21 shared ones plus a
   repository's own (SushiEngine has 16), runs the checker test suites under `tools/tests` and
   `K_EXTRA_TEST_FOLDERS` on every commit, and when the disk differs from the index
   `StagedTree.write` checks out the whole index into a temporary folder.

A gate that refuses a change for something the change did not cause teaches people to get past it,
and a gate that takes minutes is run less often.

## Solution

Owner's ruling, 2026-12-10: "the commit hook is too strict and blocks work; redesign it." The
same day the owner added that checking the whole tree in the hook is wrong, and that removing the
pre-commit hook entirely is a serious option because it often does no good.

Owner's ruling, 2026-12-10, final: **option A.** The pre-commit hook is removed at the root, in
every Sushi repository. The commit-msg hook stays: the subject grammar, the pages that follow the
change, the tests trailer. Tree-wide and file checkers run only through
`python -m sushicore.tools check .` and CI. A rule whose result changes with the date (the backlog
age limit, the grace of closed work) never fails a gate; it reports.

Owner's ruling, 2026-12-10, on push: there is no pre-push hook. Checkers run only through
`python -m sushicore.tools check .` and CI; `commit-msg` is the one git hook. Phase 4, which ran
ratchet and tree checkers at push, is withdrawn.

The direction: **the hook judges the change, not the tree.** A finding refuses a commit only when
the commit caused it. What depends on several files is judged at the tip of a branch and in CI.
What depends on the date gates nothing.

### The two options that were weighed

CI already runs the full check on every Sushi repository (`python -m sushicore.tools check .` in
`.github/workflows/ci.yml` of SushiCore and SushiEngine), so either option kept a full gate before
merge.

| | A: no pre-commit hook (ruled) | B: a per-file pre-commit hook |
| --- | --- | --- |
| Runs at commit | `commit-msg` only | `commit-msg`, and the file-class checkers on the staged files |
| Caught at commit | A malformed subject, a page left behind, a missing tests trailer | The same, plus a broken licence block or Doxygen form, a public header without its export macro, a test without its size, a malformed log call, a workflow GitHub rejects, a design document's frame, the changelog's form, in the files the commit changes |
| Cost per commit | Under a second | Budget of 5 seconds at the 95th percentile |
| When a file fault shows | At `check` or in CI, often several commits after the one that made it | At the commit, with the file still open |
| History | Commits in between carry file faults, fixed by a later commit | Each commit is clean on the file rules |
| What can be gamed | Nothing at commit | The baseline, but a change to it shows in the diff and CI judges it |
| What can go wrong | A red CI run collects many faults from many commits at once | The budget creeps as checkers are added |

### Decisions

- Every checker declares one class: **file**, **ratchet** or **tree**. The class decides where it
  runs. No list of checkers lives in the hooks.
- `tools/known_findings.toml` stays as the baseline, judged per scope: a CI run fails
  only when the count in a scope it touches grows. A count that falls never fails one.
- A rule whose result changes with the date and no commit (the backlog age limit, `K_AGE_LIMITS`
  in `source/sushicore/backlog/order.py`, and `K_CLOSED_GRACE_DAYS` in `check_docs_layout.py`)
  gates nothing. `backlog check --report`, `backlog list --late`, `backlog next` and
  `check_docs_layout.py --report` report it. A checker holds such a rule in its `reports` table,
  which `--report` prints and which never fails the checker.
- The checker test suites run in `check` and in CI, never in a hook. `check` runs their `unittest`
  cases; the pytest functions of `test_check_package_layers.py` run in CI alone. A test file name
  under which `unittest` finds no case fails, because until 2026-12-30 such a file passed without a
  test having run; the owner approved this that day.
- A rule added to a checker lands, in the repository that adopts the new SushiCore pin, with the
  baseline entries for what it finds, so a pin bump never turns an untouched module red.
- No skip mechanism exists. There is nothing to skip: the one commit hook, `commit-msg`, reads only
  the message and the staged change and runs in under a second.

### Answered questions

1. Option A or option B for the commit: A, by the owner's ruling above.
2. Does the nightly job fail on a date rule (a P1 past 14 days)? No: it reports only.
3. Do `source/sushicore/tools/hooks` and `source/sushicore/tools/checking` move from RELEASE_TRAIN
   to this topic? Yes: hooks and checking move to COMMIT_GATE. RELEASE_TRAIN keeps
   `source/sushicore/tools`, and `design owner` takes the deepest named module.
4. Is `SUSHI_HOOK_SKIP` allowed? No skip mechanism is needed: there is nothing to skip, and
   `commit-msg` is fast.

## Literature review

- **Git hooks.** `pre-commit` takes no parameters; `commit-msg` takes the message file
  ([githooks](https://git-scm.com/docs/githooks)). `git commit --no-verify` bypasses both commit
  hooks. Taken: no local hook can be made unskippable, so the backstop is CI.
- **The pre-commit framework** ([pre-commit.com](https://pre-commit.com/)) passes each hook the
  staged file names, stashes unstaged changes, assigns hooks to `stages` such as `pre-push`, and
  skips named hooks through `SKIP=<id,...>` instead of `--no-verify`, which skips all. Taken: file
  names as input, a stage per check, a named skip. Rejected: adopting the framework itself, since
  the checkers are already one Python package and a second runner adds a dependency for no gain.
- **Baselines.** detekt stores `<RuleID>:<FileName>:<Finding_Signature>` IDs under `CurrentIssues`
  and reports only findings not in the file
  ([detekt baseline](https://detekt.dev/docs/introduction/baseline/)). ESLint's bulk suppressions
  write `eslint-suppressions.json` with `--suppress-all`, enforce rules on new code only, and exit
  non-zero when a suppression is left whose finding is gone, unless `--pass-on-unpruned-suppressions`
  is given ([ESLint suppressions](https://eslint.org/docs/latest/use/suppressions)). Ruff has no
  baseline file; it adopts an old codebase by writing `noqa` comments with `--add-noqa`
  ([Ruff linter](https://docs.astral.sh/ruff/linter/)). Taken: counts per rule and path, as
  `known_findings.toml` has. Taken from ESLint: a stale suppression is judged apart from a new
  finding; here it fails CI, not the commit. Rejected: detekt's signatures, which break on a
  reformat (detekt says so for auto-formatting), and Ruff's inline comments, which spread the
  baseline through the source.
- **Ratchets.** Betterer saves a result to `.betterer.results`, updates it when the result improves
  and fails when it gets worse
  ([Betterer](https://phenomnomnominal.github.io/betterer/docs/introduction)). Spotless's
  `ratchetFrom 'origin/main'` formats only the files changed since that ref
  ([Spotless Gradle plugin](https://github.com/diffplug/spotless/tree/main/plugin-gradle)). Taken:
  a count that may only fall, and a scope bounded by what the branch changed.
- **Presubmit at scale.** Chromium's `git cl` loads every `PRESUBMIT.py` above the changed files and
  hands each check its `AffectedFiles()`; checks named `...Upload` and `...Commit` run at different
  moments, and `--bypass-hooks` skips them
  ([Chromium presubmit scripts](https://www.chromium.org/developers/how-tos/depottools/presubmit-scripts/)).
  Its documentation warns that a check reading only changed files misses a change to shared
  settings that breaks other files. Taken: checks scoped to the affected files, a later moment for
  the costlier ones, and a settings change widening the scope (Design). Google's static analysis
  at code review reports issues "before the problematic code is checked into the codebase"
  (Sadowski et al., "Lessons from Building Static Analysis Tools at Google", CACM 61(4), 2018,
  [abstract](https://research.google/pubs/lessons-from-building-static-analysis-tools-at-google/)).
  Google's TAP cannot "regression test each code change individually" (Memon et al., "Taming
  Google-Scale Continuous Testing", ICSE-SEIP 2017,
  [abstract](https://research.google/pubs/taming-google-scale-continuous-testing/)). Taken: a cheap
  check per change and a full one on a later boundary.

Citations not yet checked:

- TAP's split into presubmit and postsubmit runs: the abstract read above does not describe it; the
  paper's body would settle it.
- Sadowski et al.'s claims about results on changed lines only and their 10% effective false
  positive target: the CACM page refused the fetch and only the abstract was read.
- Meta's presubmit practice: no source was read.
- ktlint's `--baseline`: only a search summary of the 1.1.0 CLI page was read; the current page
  returned 404.
- ESLint: which release added bulk suppressions, and whether the file counts findings per file and
  rule; the page read says neither.

## Design

### Checker classes

A checker declares its class beside its rule table, as a field of `Checker` in
`source/sushicore/tools/checking/checker.py`, plus whether a rule reads the date. A repository's own
checker that declares nothing is `tree`.

| Class | A finding depends on | Judged on | Baseline scope | Runs at |
| --- | --- | --- | --- | --- |
| file | One file's text and the settings | The files a change touches | (checker, rule, file) | `check`, CI |
| ratchet | Several files of one module | Each module holding a file the change touches | (checker, rule, module) | `check`, CI |
| tree | Files across modules, or the history | The tip of the branch | (checker, rule, path) as today | `check`, CI on the pull request |

A rule that reads the date sits in its checker's `reports` table: `--report`, `backlog check --report`
and a nightly job print it, and it fails nothing.

The classes of the shared checkers, from each module's docstring; phase 1 confirms each by reading
its rules:

| Checker | Class |
| --- | --- |
| `check_source_comments`, `check_logging`, `check_test_sizes`, `check_test_value`, `check_workflows`, `check_changelog`, `check_design_format`, `check_agnostic`, `check_benchmark_page`, `check_secrets` | file |
| `check_layering`, `check_umbrella`, `check_test_mirror`, `check_package_layers`, `check_config_reads` | ratchet |
| `check_docs_truth`, `check_docs_facts`, `check_design_topics`, `check_docs_layout`, `check_backlog`, `check_module_install`, `check_test_odr`, `check_probes`, `check_sushicore_pin`, `check_agent_files`, `check_duplication` | tree |
| `check_docs_follow` | tree (history); its per-commit half stays in `commit-msg` |

In SushiEngine, `check_export_macros` is file and `check_design_citations` is tree. The other 14
own checkers are unread and default to tree until phase 1 classifies them.

A change to a file a checker reads as configuration (`tools/settings.py`, the terms file of
`check_agnostic`, `docs/.docs_truth_allow`) puts every file of that checker in scope, the gap
Chromium's documentation names.

### The commit-msg hook

It keeps all three checks it has: the subject grammar (`commit_subject`), the pages that follow the
staged change (`docs_follow.page_problems`), and the tests trailer when `K_TESTS_LINE` is set. Each
reads only the message and the staged change. `python -m sushicore.tools install-hooks .` points
`core.hooksPath` at `tools/hooks`, which holds `commit-msg`, and deletes a `pre-commit` file in
`tools/hooks` or in the git folder's `hooks` whose text runs `sushicore.tools.hooks.pre_commit`.

### What a change takes from the tests

The hook compares the staged test files of a `fix` or a `feat` with their parent and prints the cases
that are gone, the cases that assert less and the new skips (`testing/weakened_tests.py`). It refuses
nothing: a promise that changed changes its test, and only a reader can tell the two apart.

### Notes

A checker's `advice` table holds the rules that can be wrong about a line. `check` prints what they
find as `note: ...` and passes. `check_duplication` has no other rule, and `check_agent_files` uses it
for a repository whose `AGENTS.md` has no `Packs:` line.

### One process per checker

Measured on 2026-12-31 with 24 checkers, eight at once, warm disk cache. One process per checker took
4.1 s in this repository and 1.2 s in sushiskills; every checker in turn inside one process took
12.6 s and 3.2 s. Eight worker processes that each ran several checkers took 4.0 s and 1.0 s. The time is the
checkers' own reading and matching, so each keeps its process.

### Records a change touches

Owner's ruling, 2026-12-22: agents forget to update designs and the backlog, so the tools name what
a change touches, and neither hook refuses for it.

`hooks/record_reminder.py` takes changed paths and returns one line per open entry whose `Source`
covers one of them, and one per topic that owns a changed module file while its own pages did not
change. It also lists a file of a `docs/agent/` folder opened after 2026-12-22, and a `SPEC.md`
changed while nothing under `docs/design/` was. `commit-msg` prints the lines after it accepts a
commit.

A Claude Code `Stop` hook sent the agent back for the same records from 2026-12-22 until the owner
removed it the same day. It drew one line of excuse per record and closed none, and it ran in one
harness only. What keeps the backlog down is the gate on opening an entry, which is in the
`backlog` commands themselves (`BACKLOG`).

### Cross-file references

Cross-file references are judged at the tip of the branch, in CI, and by `check` on a clone. A
docs commit citing code that a later commit of the same branch adds passes, because the citation
resolves at the tip. Commits in between may hold a dangling citation; that costs nothing to
bisection, which concerns builds and tests.

### The baseline

`tools/known_findings.toml` keeps its shape: checker, rule, path, count, backlog. CI reads it
per scope as above. A ratchet entry's path is the module folder. CI on the pull request
judges the whole file, as `apply_baseline` does today: a grown group, an entry that is gone or
shrank, and an entry whose backlog ID is closed each fail CI. `known_findings ROOT --tighten`
lowers each count to what is found and removes entries found zero times. It never raises a count.
Raising one, or adding an entry, stays `--write --backlog ID`, so a person or an agent writes it
by hand and the change shows in review.

### SOLID seams

`check` and CI select checkers by their declared class and never name one (open for a new
checker, closed for the gates). The scope arithmetic, counting by (checker, rule, scope) against
the baseline, is one pure function shared by `check` and CI, with the caller supplying the
scope. A date rule is a second table of the same `Checker`, so a checker moves a rule between
gating and reporting without the runner naming it. `check_all` keeps its role as the full run,
which also removes the need to move `check_all`'s plan into its own module.

### Set aside

- A per-file pre-commit hook (option B): the owner ruled for A on 2026-12-10.
- A differential check against the merge base without a baseline file: it runs every check twice
  or needs a findings cache keyed by tree, and it cannot hold a reviewed exception.
- Running tree checkers at commit on a cached tree: the cache cannot see code not yet staged, which
  is failure 2.
- The pre-commit framework: see Literature review.
- Refusing a commit that changes a topic's module without the topic or a `Design: <TOPIC> unchanged`
  line: the owner ruled against a stricter gate on 2026-12-22.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | Every shared checker and every own checker of SushiCore and SushiEngine declares a class and whether it reads the date; acceptance: a test fails when a checker `check_all` plans has none | planned |
| 2 | Date rules leave every gate; acceptance: `check` on an unchanged tree gives the same result with the clock set 365 days ahead | built |
| 3 | The hooks record their time; acceptance: `python -m sushicore.tools hook-times` prints the 95th percentile of commit-msg from 20 recorded commits | withdrawn |
| 4 | Pre-push judges ratchet and tree checkers at the tip of each pushed ref; acceptance: a push whose first commit cites a file its third commit adds passes, and one whose tip leaves the citation dangling is refused | withdrawn |
| 5 | The baseline is judged per scope in CI and tightened by command; acceptance: fixing a baselined finding in passing never fails a commit, and the pull request's CI fails until `known_findings --tighten` has lowered the count | planned |
| 6 | The CI list of commits that bypassed the hook; acceptance: a commit made with `--no-verify` that breaks a file rule appears by hash in the CI job's output, and the job passes | withdrawn |
| 7 | Every Sushi repository with `tools/hooks/` carries `commit-msg` as its only hook, and CI runs the full check, at the SushiCore release that ships this topic; acceptance: the release train's walk ends with each repository's pin at that release, `tools/hooks/` holding `commit-msg` alone, and its CI workflow running `python -m sushicore.tools check .` | planned |
| 8 | The commit-msg hook names the backlog entries and design topics a change touches, and does not refuse; acceptance: the tests of tests/tools/hooks pass | verified |
| 9 | The hook prints what a fix or a feature takes from the tests, and `check` prints the notes of the rules that can be wrong; acceptance: the tests of tests/tools pass and `check` in a repository with a copied function prints a note and exits 0 | built |

Phase 7 covers the 18 repositories under the owner's workspace that held `tools/hooks/pre-commit`;
that file is removed from each of them. Each needs its pin moved and its baseline written for the
rules phase 1 reclassifies.

## Open questions

None.
