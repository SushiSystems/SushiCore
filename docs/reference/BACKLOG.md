# Backlog

**Describes:** `source/sushicore/backlog`

The backlog of a repository is its remaining work and the conditions a reader meets, kept as one
table of `B-<n>` entries per area in `docs/backlog/` and changed only through the `backlog`
commands. Every module CLI registers the group as `<cli> backlog`; a repository without a CLI runs
`python -m sushicore.backlog next`. The examples on this page are in that module form. The code is
[`sushicore.backlog`](../../source/sushicore/backlog/README.md).

## The store

```
docs/backlog/
    README.md          generated: each area counted by state and priority, and the pins
    backlog.toml       the areas and the owner's pins
    ids.toml           the next number and every number ever closed
    ID_MAP.md          written once by migrate: each RW-<n> and KI-<n> and the B-<n> it took
    <AREA>.md          one file per area, holding one table
    detail/<ID>.md     the explanation of an entry that does not fit its row
```

An area file:

```
# Physics

| ID | Pri | State | Title | Done when | Blocked by | Source | Origin | Opened |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B-461 | P1 | decision | Choose the matter solver route | The owner has chosen AVBD or XPBD |  | `docs/design/PHYSICS/README.md` |  | 2026-10-21 |
| B-462 | P2 | blocked | The cantilever wave runs 1.83 times too fast | the fix from the toolchain is taken | external: the fix from the toolchain |  | toolchain | 2026-10-21 |
```

| Column | Rule |
| --- | --- |
| `ID` | `B-<n>`, taken from `ids.toml`; a closed number is never used again |
| `Pri` | `P0`, `P1`, `P2` or `P3` |
| `State` | `decision`, `open`, `blocked` or `unmeasured` |
| `Title` | What is to be done, or the condition a reader meets; at most 90 characters |
| `Done when` | One acceptance criterion; at most 160 characters |
| `Blocked by` | Filled when the state is `blocked` and only then: IDs, `<repository> B-<n>`, or `external: <reason>` |
| `Source` | Empty, or one path from the repository root in backticks with an optional `§<n>`; the path exists |
| `Origin` | Empty when the cause is the repository's own; else `toolchain`, `dependency`, or a sibling's entry written `<repository> B-<n>` |
| `Opened` | The ISO date the entry was written |

Rows are sorted by ID and a pipe inside a cell is written `\|`, so a change to one entry is a
one-line diff. An entry for a condition a reader meets keeps its symptom and its workaround in its
detail file.

## States

| State | Means |
| --- | --- |
| `open` | Work to be done |
| `blocked` | Waits on the entries or the external reason in `Blocked by` |
| `unmeasured` | Built work whose acceptance is a run or a measurement rather than a commit |
| `decision` | Waits on the owner's ruling; never given to an agent |

`unverified` is not a state. It is a mark `list` and `next` derive on each read, described under
the commands below, and it is told apart from `unmeasured`, which is stored.

## Priority and order

| Priority | Means | Age limit |
| --- | --- | --- |
| P0 | Data loss, a broken gate, a regression in a release, a security fix after disclosure | 2 days |
| P1 | A defect with no workaround, or work that blocks other work | 14 days |
| P2 | A defect with a workaround, or a missing check that let a defect through | 90 days |
| P3 | An improvement | 180 days, then reviewed |

An entry past its limit is late. `python -m sushicore.backlog next` returns, in order: the owner's
pins that are ready, in their listed order; then every other ready entry by priority, then the
oldest first, then by ID. An entry is ready when it is `open` or `unmeasured`, or `blocked` only by
entries of this repository that are closed. A `decision` is never returned;
`python -m sushicore.backlog decisions` lists them. The pins are at most ten IDs in `backlog.toml`.

## Commands

| Command | Does |
| --- | --- |
| `python -m sushicore.backlog list [--area A] [--state S] [--priority P0..P1] [--origin O] [--late] [--json]` | Lists entries; `--origin` takes `own`, `toolchain`, `dependency` or a sibling's repository |
| `python -m sushicore.backlog show <ID> [--json]` | Prints an entry and its detail file |
| `python -m sushicore.backlog next [--count n] [--json]` | Prints the work to take, first to last |
| `python -m sushicore.backlog here <PATH>... [--json]` | Lists the open entries whose `Source` covers a path, to read before changing it |
| `python -m sushicore.backlog decisions [--json]` | Lists the entries waiting for the owner |
| `python -m sushicore.backlog flow [--days n] [--json]` | Measures the entries opened and closed in the last `n` days, 14 by default, from git |
| `python -m sushicore.backlog stale [--days n] [--json]` | Lists the entries opened more than `n` days ago, 14 by default, for the owner's triage |
| `python -m sushicore.backlog add work --area A --priority P --title T --done-when D [--source S] [--blocked-by IDS] [--decision] [--json]` | Adds work and prints its ID |
| `python -m sushicore.backlog add issue --area A --title T --done-when D --symptom S --workaround W [--origin O] [--priority P] [--source S] [--blocked-by IDS] [--json]` | Adds an entry for a condition a reader meets, writes its symptom and workaround into its detail file, and prints its ID |
| `python -m sushicore.backlog set <ID> <column> <value>` | Changes one column |
| `python -m sushicore.backlog move <ID> <AREA>` | Moves an entry to another area |
| `python -m sushicore.backlog close <ID> [--commit <hash>] [--json]` | Deletes the entry, its detail and its pin, records the ID as closed, and prints its changelog line; the line names the commit only when one is given, so the close can be made in the commit that does the work |
| `python -m sushicore.backlog pin <ID> [--at n]`, `python -m sushicore.backlog unpin <ID>` | Changes the pins |
| `python -m sushicore.backlog area list [--json]`, `python -m sushicore.backlog area add <AREA>`, `python -m sushicore.backlog area merge <INTO> <FROM>` | Lists, adds or merges areas |
| `python -m sushicore.backlog renumber [--target main]` | Merges both sides of a conflicted `ids.toml`, rewrites the index and gives each entry that shares an ID with a different one the next free number |
| `python -m sushicore.backlog migrate` | Moves a store of `RW-<n>` and `KI-<n>` tables to one table of `B-<n>` per area and writes `ID_MAP.md` |
| `python -m sushicore.backlog check [--report]` | Checks every rule below, a late entry among them |

`add issue` takes `own` as its origin and `P2` as its priority unless told otherwise. An entry
whose origin is not `own` is blocked on that origin unless `--blocked-by` names another block: on
the sibling's entry, or on `external: the fix from the toolchain` or
`external: the fix from the dependency`.

Every change refuses a value that breaks a rule of its kind, writes the files it touched and
regenerates `README.md`. `close` refuses an ID another open entry cites in `Blocked by` or
`Origin`; its changelog line is for the caller to write into `CHANGELOG.md`. A refusal is a
`BacklogError`, which a CLI prints as one line.

`list`, `next` and `here` mark an open entry `unverified` when a commit after the last green
`source/sushicore/tools/check_all.py` run names it in its `Backlog:` line; their JSON carries it as
`"Unverified"`. A commit that changes nothing but `docs/backlog/` and `docs/reference/CHANGELOG.md`,
closes or records entries and carries no work, so it marks nothing. That run writes the commit it checked to `.git/sushicore/verified`, a stamp that is
never committed. Without a stamp nothing is marked and the text output ends with one line saying
so. The state is derived on each read and never stored; `docs/design/BACKLOG/README.md` holds the
ruling.

## Moving a store to `B-<n>`

A store that still holds the two tables, remaining work as `RW-<n>` and known issues as `KI-<n>`,
is moved once with `python -m sushicore.backlog migrate`. Until then every other command refuses
its `ids.toml` and names that command. The move:

- keeps the number of each `RW-<n>` as `B-<n>`, and gives each `KI-<n>` the next free number, in
  number order;
- writes a known issue's symptom as the title and its symptom, workaround and fix into its detail
  file; an issue of another origin is blocked on that origin, one whose fix is open work is
  blocked on that entry, one without a workaround takes `P1` and one with a workaround `P2`;
- renames the local IDs in `Blocked by`, the pins and the detail files, and writes one counter to
  `ids.toml`;
- writes `ID_MAP.md`, one row per old ID and the ID it took.

Git history and old changelog lines keep the old ID as written. `show`, `close` and the reference
check read an old ID through `ID_MAP.md`, in this repository and in a sibling's. A store that holds
`B-<n>` already is refused.

## A commit and the backlog

A `Source` covers a path when it names the path or a folder that holds it. A path under `docs/` is
a citation, not a place of work, so neither rule below reads it. In a repository that sets
`K_TRAILER_SINCE`, the `commit-msg` hook refuses a commit that:

- changes a path an open entry's `Source` covers, and neither closes that entry nor names it in
  its `Backlog:` line, so work an agent touched is closed or left open on purpose;
- opens more than three entries whose `Source` covers a path it changes, the remainder of its own
  change; that work is finished in the commit, or kept in the one entry of its work folder.

`StagedChange` and `admission_problems` hold the two rules; the hook reads the change and the
store and prints each refusal.

## Flow and triage

`python -m sushicore.backlog flow` reads from git when each entry opened and closed and which
paths each commit changed. For a window of days ending today it prints the entries opened, the
entries closed, the entries closed the day they opened, the entries open now, and the open entries
whose `Source`, outside `docs/`, a commit changed on a day after the entry opened. A backlog whose
entries close the day they open and leave little changed and open is used as the list of the work
in hand; one whose open count grows while that last count rises is not.

`python -m sushicore.backlog stale` lists the entries opened more than the triage age ago, 14 days
by default, the oldest first, each with the number of later commits that changed its `Source`. An
entry with later commits was touched and left open: it is closed, or kept with its reason. One
with none is kept, given another priority, or dropped by the owner, who rules on the list as a
whole.

## Two branches, one ID

Two branches that each add or close an entry can conflict in `ids.toml`, in the index and, when
both touch one area, in that area's file. Two that each add an entry also take the same number,
which git merges without a conflict.

After such a merge, `python -m sushicore.backlog renumber` is the one command to run. It reads
both sides of every conflict, takes the highest counter and the union of the closed numbers for
`ids.toml`, rewrites the index, keeps an ID on the entry the target branch holds, gives the other
the next free number and prints each change. The prose that cites a renamed ID is the caller's to
rewrite. A conflict in `backlog.toml` is resolved by hand, and
`python -m sushicore.backlog check` says so.

## Check

`python -m sushicore.backlog check` fails the findings below. A file of the store that holds merge
conflict markers, or a configuration or counter file that cannot be read, is reported alone, since
every other rule would report what the unread files hide.

- a file of the store that holds merge conflict markers, with the remedy;
- a configuration, a counter file or an area file that cannot be read, and an area file that is
  not in the shape the tool writes, the two tables of `RW-<n>` and `KI-<n>` among them;
- a file in `docs/backlog/` other than `backlog.toml`, `ids.toml`, `README.md`, `ID_MAP.md`,
  `detail/` and an area named in `backlog.toml`, and an area name that is not upper case words joined by `_`;
- a value that breaks its column's rule;
- an ID used twice, at or past its counter, or already closed;
- a `Source` path that does not exist;
- a cited ID that names no open entry here, or in a sibling checked out beside the repository,
  an ID from before `B-<n>` read through the `ID_MAP.md` of the repository that owns it;
- a `blocked` entry whose blocks are all closed;
- an entry past the age limit of its priority, which is done or given another priority with `backlog set`;
- a table whose rows are not sorted;
- more than ten pins, and a pin that names no open entry or names a decision;
- a detail file whose entry is closed;
- a `README.md` that is not what the entries say.

A design topic's phases are read with the `design` commands; no entry mirrors them.

A repository without `docs/backlog/` has nothing to check.
