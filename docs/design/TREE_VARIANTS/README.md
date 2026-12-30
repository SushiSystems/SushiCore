# Tree variants

**Status:** Open — phases 7 and 8 to be verified
**About:** What a build tree is called: its compiler, its build type and the flags that change what it holds
**Modules:** `source/sushicore/build_tree.py`, `source/sushicore/tree_name.py`, `source/sushicore/tree_catalog.py`, `source/sushicore/compiler_name.py`

## Problem

A tree was `build/<name>-<type>`, and the name of the plain one was `default`. That word said nothing:
it was Intel's DPC++ in SushiRuntime, MSVC in SushiLog and clang++ in SushiDSP, and it would have meant
SushiSYCL the day the default toolchain changed. The build type stood last and the flags on both sides of
the toolchain, as in `asan-sushisycl-release` and `sushisycl-distributed-debug`, so code that had
to read a name apart guessed where one word ended.

A flag that changes what a tree holds and has no tree of its own is worse. `--distributed` of `sr`, `sb`
and `sa` and `--inference` of `st` reached CMake as a cache variable and reconfigured the plain tree, so
building the feature destroyed the plain build, and building plain again destroyed the feature's.

## Solution

A tree is `build/<compiler>-<type>` and then the words of its flags, in a fixed order. A flag that is off
adds nothing.

| Command | Tree |
| --- | --- |
| `sr build -t release` with SushiSYCL | `build/sushisycl-release` |
| `sr build -t debug --distributed` with Intel's DPC++ | `build/intel-llvm-debug-distributed` |
| `sr build -t asan` with SushiSYCL | `build/sushisycl-release-asan` |
| `sl build` with MSVC | `build/msvc-debug` |
| `st build -t release --inference` with clang++ | `build/clang-release-inference` |

A variant tree is compiled from empty the first time. It is not seeded from a copy of another
tree: the tree's absolute path is in its compile commands, so ninja would rerun every command of
the copy, and CMake refuses a cache that moved.

## Literature review

- **Cargo** ([build cache](https://doc.rust-lang.org/cargo/reference/build-cache.html)) builds into
  `target/<triple>/<profile>` when a target is named: what compiles, then how. It leaves the triple out for
  the host, which is the word `default` in another form.
- **vcpkg** ([triplets](https://learn.microsoft.com/en-us/vcpkg/concepts/triplets)) names a target by processor,
  system and linkage in one hyphenated lower-case word, such as `x64-windows-static-md`.
- **Conan** ([`cmake_layout`](https://docs.conan.io/2/reference/tools/cmake/cmake_layout.html)) builds in a
  folder named by the settings and options a person lists, as `apple-clang-shared_true` for the compiler
  and `shared`.

## Design

### The name of a tree

- `TreeName` holds the parts and gives the folder. No code reads a folder's name back into parts.
- **The compiler** is the SYCL toolchain by its name in the table of toolchains, where the project
  lets a person choose one. In any other project it is the word `compiler_name` gives the compiler:
  `clang`, `gcc`, `icx`, `msvc`, and `cxx` for one it does not know. The chosen toolchain is always in the
  name, the default one too, so moving the default renames no tree.
- **The build type** is the CMake build type in lower case.
- **The flags** follow in this order: the sanitizer (`asan`, `tsan`), then the features in the order the CLI
  declares them, with `any-machine` last. The word of a feature is its flag without the dashes.
- A flag gets a word only when turning it on or off recompiles the tree. `--benchmarks`, `--no-test`,
  `--examples` and `-j` have none. `pkg-<key>` trees of library packages are named by their key.
- `sushicore` owns the naming. A CLI declares each feature as a word and the CMake variable it
  sets, and gets back the words, and the `ON` or `OFF` define of every declared feature. A new
  feature needs no change in `sushicore`.

### Trees of the former names

A tree is tied to its path, so renaming one means compiling it from empty. `TreeName.directory` therefore
returns a tree that was configured under its former name while that tree is there and none of the new name is.
Nothing is renamed or removed. Once a person cleans the old tree, the next build makes one with the new
name. A former name says no compiler in a project without a choice of toolchain, so there the compiler in the
tree's cache decides whose it is.

`former_tree_name` holds the old rule in one place. The functions that named trees before, and the tables
`register_clean_command` took, still answer through it, deprecated, until each CLI has moved.

### What clean selects

A CLI hands `clean` one `TreeCatalog`: what each `--type` stands for, the word of each sanitizer and the
features. A type without another option selects the plain tree of that type; a sanitizer or a feature
without a type selects its tree of every type; no option selects every tree. Each selection covers the
trees of the former names.

### What a build refuses

- A configure is refused when the feature values in the tree's cache differ from the tree's name,
  and when a `-D` sets a feature variable directly. This mirrors `refuse_another_build_type`.
- The same flag selects the tree in `test`, `run`, `bench` and `clean`, in `sr package` and in
  `sa train`. `sr run --distributed` runs a program of the distributed tree, and `st infer` and
  `st model add` always read the inference tree. The shared `package` command of `sb`, `sa` and
  `st` takes a variant tree through `--build-dir`.
- A command without the flag works in the plain tree with the feature off. The cached value is
  never inherited. This is a user-visible change in `sb` and `sa` and takes a changelog entry.
- A `--build-dir` tree keeps the path it is given; the feature flags still set its defines, since
  library package builds pass both.

### Order of work

`sushicore`, then the CLIs in package dependency order, then `se`. A phase is verified by
the unit tests of its CLI, which record the cmake command lines; no phase takes a build. Each CLI
raises its `sushicore` floor to the release that carries what it calls.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | sushicore names a tree from its enabled features, refuses a cache that disagrees, and clean selects variant trees; checked by its unit tests | verified |
| 2 | sr commands name the distributed tree under --distributed; checked by the CLI's unit tests, with no build | verified |
| 3 | sb commands name the distributed tree under --distributed; checked by the CLI's unit tests, with no build | verified |
| 4 | sa commands name the distributed tree under --distributed; checked by the CLI's unit tests, with no build | verified |
| 5 | st commands name the inference tree; checked by the CLI's unit tests, with no build | verified |
| 6 | `TreeName`, `TreeCatalog` and `compiler_name`, with the trees of the former names used on, clean and the packing commands on them; checked by sushicore's unit tests | built |
| 7 | sl, sp, sy, sr, sb, sa, sd and st name their trees through `TreeName`; checked by each CLI's unit tests, with no build | planned |
| 8 | se names its trees through `TreeName`, and `--sanitize` gets a tree of its own; checked by its unit tests, with no build | planned |

## Open questions

- Whether `sa build --sycl-targets` becomes a feature. It changes an existing tree the same way, and
  takes a list, so its name would need a hash. The owner wants to discuss it separately.
