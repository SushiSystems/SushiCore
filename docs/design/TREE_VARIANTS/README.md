# Tree variants

**Status:** Shipped — 2026-12-17
**About:** A flag that changes what a build tree contains names a tree of its own
**Modules:** `source/sushicore/build_tree.py`

## Problem

A tree is `build/<name>-<type>`, and every CLI picks `<name>` from the sanitizer alone.
`--distributed` of `sr`, `sb` and `sa` and `--inference` of `st` reach CMake as a cache variable
and reconfigure `default-<type>`. Building a feature therefore destroys the plain build of that
type, and building plain again destroys the feature build. In `sr`, `SR_DISTRIBUTED` is a define
on every module unit, so each switch recompiles all of them.

What a later build without the flag does differs: `sr` turns the feature off, `sb` and `sa` keep
the cached value, and `st` reconfigures while its cache keeps the variable on.

## Solution

An enabled feature is part of the tree's name, after the sanitizer and in a fixed order. No
feature is `default`.

| Command | Tree |
| --- | --- |
| `sr build -t release` | `build/default-release` |
| `sr build -t release --distributed` | `build/distributed-release` |
| `sr build -t debug --distributed` | `build/distributed-debug` |
| a sanitized debug build with `--distributed` | `build/asan-distributed-debug` |
| `st build -t release --inference` | `build/inference-release` |

A variant tree is compiled from empty the first time. It is not seeded from a copy of the default
tree: the tree's absolute path is in its compile commands, so ninja would rerun every command of
the copy, and CMake refuses a cache that moved.

## Literature review

None.

## Design

- `sushicore` owns the naming. A CLI declares each feature as a word and the CMake variable it
  sets, and gets back the tree name and the `ON` or `OFF` define of every declared feature. A new
  feature needs no change in `sushicore`.
- A configure is refused when the feature values in the tree's cache differ from the tree's name,
  and when a `-D` sets a feature variable directly. This mirrors `refuse_another_build_type`.
- The same flag selects the tree in `test`, `run`, `bench` and `clean`, in `sr package` and in
  `sa train`. `sr run --distributed` runs a program of the distributed tree, and `st infer` and
  `st model add` always read the inference tree. The shared `package` command of `sb`, `sa` and
  `st` takes a variant tree through `--build-dir`.
- A command without the flag works in the default tree with the feature off. The cached value is
  never inherited. This is a user-visible change in `sb` and `sa` and takes a changelog entry.
- A `--build-dir` tree keeps the path it is given; the feature flags still set its defines, since
  library package builds pass both.
- An existing `default-<type>` configured with a feature on is refused with a message that names
  the clean command. `sushiruntime/build/default-release` is one as of 2026-12-16.

### Order of work

`sushicore`, then `sr`, `sb`, `sa` in package dependency order, then `st`. A phase is verified by
the unit tests of its CLI, which record the cmake command lines; no phase takes a build. Each CLI
raises its `sushicore` floor once a release carries `tree_variants`.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | sushicore names a tree from its enabled features, refuses a cache that disagrees, and clean selects variant trees; checked by its unit tests | verified |
| 2 | sr commands name the distributed tree under --distributed; checked by the CLI's unit tests, with no build | verified |
| 3 | sb commands name the distributed tree under --distributed; checked by the CLI's unit tests, with no build | verified |
| 4 | sa commands name the distributed tree under --distributed; checked by the CLI's unit tests, with no build | verified |
| 5 | st commands name the inference tree; checked by the CLI's unit tests, with no build | verified |

## Open questions

- Whether `sa build --sycl-targets` and `sr build --rocm` become features. Both change an existing
  tree the same way; `--sycl-targets` takes a list, so its name would need a hash. The owner wants
  to discuss them separately.
