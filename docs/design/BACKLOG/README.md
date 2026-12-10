# Backlog

**Status:** Shipped — 2026-11-28
**About:** The backlog commands read and change the entries of a repository's backlog, and keep the store readable after a merge.
**Modules:** `source/sushicore/backlog`

## Problem

Two frictions of the store turned up in the review of 2026-11-21. `backlog close` required the
hash of the commit that closes the entry, which does not exist until that commit does, so one
commit in eight changed nothing but the backlog and the changelog. A store holding merge conflict
markers made `backlog check` print a TOML error and one false fault for each detail file.

## Solution

The owner's order of 2026-11-21 carried out four findings of the review:

- `backlog close` takes the commit as an option. Without it the changelog line names the ID alone,
  so an entry closes in the commit that does the work. A hash is optional because the changelog
  format asks for files and symbols and never for a hash.
- A store that cannot be read is one fault with its remedy. `renumber` stays the one command after
  a merge and says that it rewrote `ids.toml` and the index.
- `renumber` lives in `renumber.py`. The importer's file held five classes and two unrelated
  jobs, so a change to `renumber` was a change to the importer.
- `backlog import` went in 0.19.0, with `BacklogImporter`, `ImportResult`, the check for the
  retired files and the shared checker's branch for them, a release after its deprecation. None
  of the 21 repositories of the workspace holds a retired file, but the shared tests of all twelve
  repositories that carry the tools pin the check for them, and SushiEngine's CLI test lists the
  command. A removal in one commit made every one of those fail on a machine whose CLIs run the
  library from its checkout, so the command stayed for one release, as `api-stability` says, and
  SushiEngine's CLI test dropped it in the same window.

The backlog marks no entry as unverified. The owner's ruling of 2026-12-10 removed the mark: a
commit carries no `Backlog:` line, so no commit names the entry it worked on.

## Literature review

None.

## Design

`BacklogCheck.load` scans the files of `docs/backlog/` for conflict markers before it reads any
of them. A file that holds them is one fault, and `check_backlog` returns the faults of an unread
store without running the other rules, because each of them would report what the unread files
hide. Alternatives set aside: a git merge driver for `ids.toml`, which every clone would have to
register, and hash IDs, which would change every citation of an ID in the other repositories.
The merges of thirteen repositories show one in a hundred touching the backlog on both sides, so
neither pays for itself yet.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | The close: backlog close takes no commit, so an entry closes in the commit that does the work | built |
| 2 | The merge: backlog check reports a conflicted or unreadable store alone, and renumber says what it rewrote | built |
| 3 | The brick: renumber.py holds renumber alone and importer.py held the import alone | built |
| 4 | The removal: backlog import and the check for the retired files are gone | built |

## Open questions

- `source/sushicore/tools/check_all.py` still writes the hash of `HEAD` to
  `.git/sushicore/verified` after a clean run, and nothing reads that stamp since the mark went.
  Whether the stamp goes too is the owner's to decide.
