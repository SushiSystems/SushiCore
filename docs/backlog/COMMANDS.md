# Commands

| ID | Pri | State | Title | Done when | Blocked by | Source | Origin | Opened |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B-142 | P3 | open | Write one gpus slot per accelerator the machine carries, not a fixed one | resources.json holds a slot for each detected accelerator |  | `source/sushicore/testing/accelerator_slots.py` |  | 2026-11-21 |
| B-143 | P3 | open | Replace the signature feature detection of run_tests with a declared interface | run_tests asks the module for options through a protocol, not inspect.signature |  | `source/sushicore/testing/session.py` |  | 2026-11-21 |
| B-241 | P2 | open | design phase-state leaves the topic's status-line counts stale | Moving a phase with phase-state rewrites the status line's counts, with a test. |  | `source/sushicore/design/commands.py` |  | 2026-12-10 |
| B-249 | P2 | blocked | Give each tree-changing build flag a build tree of its own | every phase of TREE_VARIANTS is verified | external: running library builds, and uncommitted CLI work in sushiai and sushitrack | `docs/design/TREE_VARIANTS/README.md` |  | 2026-12-16 |
