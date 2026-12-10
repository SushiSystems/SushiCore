# Changelog

## Unreleased

- 2026-12-10 — checkers: Removed what only the pre-commit hook used, which breaks a caller of `check --skip-history` or `SUSHICORE_GIT_ROOT`; `check` takes no option (`check_all.py`, `repo_settings.py`).
- 2026-12-10 — checkers: Removed the pre-commit hook, which breaks a caller of `sushicore.tools.hooks.pre_commit` or `staged_tree`; `install-hooks` installs the commit-msg hook and deletes the old pre-commit one (`install_hooks.py`).
- 2026-12-10 — backlog: Made the age limit report instead of fail: `backlog check` passes a late entry, `rule_late` is gone, and `--report` lists the late entries beside other faults too (`check.py`, `command_read.py`).
- 2026-12-10 — checkers: Added the `reports` table of `Checker`, whose rules `--report` prints and which never fail, and moved the closed-work grace of `check_docs_layout` into it (`checker.py`).
- 2026-12-10 — docs: Recorded the owner's ruling for option A in COMMIT_GATE, which now owns `tools/hooks` and `tools/checking` and has phase 2 built (`docs/design/COMMIT_GATE/README.md`).

## v0.23.0 — 2026-12-10

- 2026-12-10 — docs: Moved the five design topics to the six sections and numbered phases, and dropped the unverified mark from the backlog topic and reference (`docs/design/`, `BACKLOG.md`, `DESIGN.md`).
- 2026-12-10 — design: Fixed `design show` raising UnicodeEncodeError on a cp1252 console; it switches standard output to UTF-8 first and reads the topic through the store's files (`commands.py`).
- 2026-12-10 — design: Numbered phases 1, 2, 3 in table order; the phase commands, Implements lines and merge name a phase by its topic and number (`store.py`, `merge.py`, `commands.py`).
- 2026-12-10 — design: Changed the topic sections to Problem, Solution, Literature review, Design, Phases and Open questions, and added the phase state `verified`, which every phase needs for a topic to ship (`model.py`, `check.py`).
- 2026-12-10 — backlog: Moved `run_git`, the part of `verification.py` that reads no commit message, into its own file (`git_runner.py`, `history.py`).
- 2026-12-10 — backlog: Removed the unverified mark; list, next and here print no mark, stamp line or Unverified key (`unverified.py`, `command_context.py`).
- 2026-12-10 — checkers: Removed the Backlog commit line; the commit-msg hook no longer asks for it or refuses a change to an open entry's Source (`commit_msg.py`, `check_backlog_trailer.py`).
- 2026-12-10 — backlog: Removed the staged-change admission rule and the release train's Backlog line (`admission.py`, `release_train.py`).
- 2026-12-10 — code: Gave the verification stamp path one owner, `check_all.py`, now that its reader is gone (B-233).
- 2026-12-10 — checkers: Closed the request to let the hook accept an entry opened and closed in one commit; the hook no longer reads backlog entries at all (B-236).
- 2026-12-08 — checkers: Made the docs truth check leave a path under `<name>/` or `<name>\` alone with its opening bracket, so a page reads the same on Linux and Windows (`check_docs_truth.py`).
- 2026-12-06 — checkers: Added the umbrella-header checker: an umbrella included outside its users, an excluded or nested include in one, a public header in none (`source/sushicore/tools/layering/check_umbrella.py`).

