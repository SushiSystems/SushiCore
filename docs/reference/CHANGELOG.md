# Changelog

## Unreleased

- 2026-12-08 — checkers: Made the docs truth check leave a path under `<name>/` or `<name>\` alone with its opening bracket, so a page reads the same on Linux and Windows (`check_docs_truth.py`).
- 2026-12-06 — checkers: Added the umbrella-header checker: an umbrella included outside its users, an excluded or nested include in one, a public header in none (`source/sushicore/tools/layering/check_umbrella.py`).

## v0.22.0 — 2026-12-06

- 2026-12-06 — sushi_packages: Left a library's CLI, tests, tools and applications out of its package's source hash, keeping its deps fragment, so such a commit rebuilds no consumer (`source_state.py`).
- 2026-12-06 — sushi_packages: Added `StaleObjectGuard`, which cleans a consumer tree whose package links name other digests than it was built against (`stale_objects.py`).
