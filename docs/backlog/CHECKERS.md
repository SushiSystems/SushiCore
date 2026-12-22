# Checkers

| ID | Pri | State | Title | Done when | Blocked by | Source | Origin | Opened |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B-200 | P1 | open | Stop mutate_diff from leaving test process chains behind | a stopped or finished run leaves no python process of its temporary tree, and each mutant runs only the tests that import the file |  | `source/sushicore/tools/testing/mutate_diff.py` |  | 2026-11-28 |
| B-231 | P1 | open | Give each test the timeout of its own size, not the largest size the run selects | a small test in a small-and-medium run times out at 1 s, and a rerun keeps its size's timeout |  | `source/sushicore/testing/size_timeouts.py` |  | 2026-12-01 |
