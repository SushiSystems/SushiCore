# Changelog

## Unreleased

- 2026-12-06 — sushi_packages: Left a library's CLI, tests, tools and applications out of its package's source hash, keeping its deps fragment, so such a commit rebuilds no consumer (`source_state.py`).
- 2026-12-06 — sushi_packages: Added `StaleObjectGuard`, which cleans a consumer tree whose package links name other digests than it was built against (`stale_objects.py`).

## v0.21.2 — 2026-12-02

- 2026-12-02 — checkers: Made the licence project fall back to the git root's name, not the pre-commit hook's temporary folder (B-234, `source/sushicore/tools/documentation/licence.py`).
