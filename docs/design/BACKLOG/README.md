# Backlog

**Status:** Shipped — 2026-12-22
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

The owner's ruling of 2026-12-22 is that a backlog shrinks. What a change opens up is part of the
change. An agent opens `P0` and `P1` entries itself and `P2` and `P3` entries only with the owner's
permission, in every harness. The repositories held 1677 open entries that day, 1576 of them `P2`
or `P3`, and the engine's added 379 in fourteen days.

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

`BacklogEditor` refuses a `P0` or `P1` entry that names no reason, and asks `owner_allows` about a
`P2` or `P3` one before it writes. The commands pass it `ask_owner`, a question at the terminal, and
take `--approved` with the owner's words, which the entry's detail file keeps. Without a terminal and
without the words the command prints the proposal and writes nothing. The owner ruled on 2026-12-31
that no window opens: it failed unseen over SSH, in CI and when the owner was away from the screen.
An agent can write words the owner never said, and the kept line is what shows it. Set aside: a
permission rule of Claude Code, which only Claude Code reads.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | The close: backlog close takes no commit, so an entry closes in the commit that does the work | built |
| 2 | The merge: backlog check reports a conflicted or unreadable store alone, and renumber says what it rewrote | built |
| 3 | The brick: renumber.py holds renumber alone and importer.py held the import alone | built |
| 4 | The removal: backlog import and the check for the retired files are gone | built |
| 5 | The gate: P0 and P1 name their reason, and P2 and P3 open only when the owner allows them in a window the command raises; acceptance: the tests of tests/backlog pass and the window answers when its buttons are pressed | verified |
| 6 | The question: a `P2` or `P3` entry is asked for at the terminal, or opened with the owner's words, and no window opens; acceptance: the tests of tests/backlog pass, and without a terminal the command writes nothing and prints the proposal | built |

## Open questions

- The age limits of 2, 14, 90 and 180 days were set without data. In the review of 2026-11-21 closed
  `P2` entries had lived 11 days at the median and 29 at most, and no `P3` entry was old enough to
  judge. They are to be set again from the ages of closed entries.
- `source/sushicore/tools/check_all.py` still writes the hash of `HEAD` to
  `.git/sushicore/verified` after a clean run, and nothing reads that stamp since the mark went.
  Whether the stamp goes too is the owner's to decide.
