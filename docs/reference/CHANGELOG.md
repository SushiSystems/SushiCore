# Changelog

## Unreleased

- 2026-12-15 — design: Made every phase command rewrite an open topic's status from its table, three or more phases in a row as a range (`store.py`, `model.py`).

## v0.25.1 — 2026-12-14

- 2026-12-14 — checkers: Made the unlinked checker skip vendored folders in any case and depth, such as `Assets/ThirdParty/` (`vendored.py`, `scanner.py`).
- 2026-12-14 — checkers: Made the unlinked checker treat `CLAUDE.md` and `AGENTS.md` in any folder as roots (`universal.py`).
- 2026-12-14 — checkers: Made the unlinked checker treat Astro and Next.js `pages/` files and `public/` files beside a package.json as roots (`js_ts.py`).
- 2026-12-14 — checkers: Made the unlinked checker stop counting `tools/known_findings.toml` as a reference to the file it excuses (B-246) (`scanner.py`).
- 2026-12-14 — checkers: Made the unlinked checker keep a Unity `.meta` file whose target exists on disk but is git-ignored from the orphan report (`check_unlinked.py`).
