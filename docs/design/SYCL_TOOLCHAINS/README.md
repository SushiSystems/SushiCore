# SYCL toolchains

**Status:** Open — phases 1-4 to be verified
**About:** One choice of SYCL toolchain for a whole build: the table of toolchains, the command that selects one, and what the choice changes in packages, trees and CMake
**Modules:** `source/sushicore/provision/toolchains`

## Problem

Four repositories compile SYCL: SushiRuntime, SushiBLAS, SushiAI and SushiEngine. Only SushiRuntime
lets a person choose the toolchain, with `sr toolchain <name>` among `intel-llvm`, `adaptivecpp`,
`oneapi` and `sushisycl`. The other three have no such setting. Each takes a compiler from
`StackConfig.resolved_compiler`, asks the package store for SushiRuntime, and its CMake reads
`SushiRuntime_SYCL_TOOLCHAIN` out of the package it gets. Read in the sources on 2026-12-25:

1. **One repository's local file decides for the others.** The nested build of SushiRuntime reads
   its own `cli/config.local.toml`. A person who ran `sr toolchain sushisycl` for a trial gets
   SushiBLAS built on SushiSYCL the next time `sb build` runs, and nothing in SushiBLAS says so.
   With `oneapi` chosen there, CMake gets `oneapi`'s rules and SushiBLAS's `clang++`, because
   `SUSHISTACK_CXX` carries the compiler down and the name of the toolchain stays behind.
2. **The package key does not hold the toolchain.** `PackageKey.toolchain` is the hash of
   `clang++ --version`, and `intel-llvm` and `sushisycl` compile host code with the same `clang++`.
   `sr toolchain` still changes the key, since it writes a file the key hashes. `SR_SYCL_TOOLCHAIN`
   in the environment does not: `compiler_identity` and `PackageKey`, run for the two names on the
   owner's machine, gave one digest. A consumer can then link a SushiRuntime of the other toolchain.
3. **Toolchains are compared by name.** Fourteen lines in five CMake files ask whether the toolchain
   is `intel-llvm` or `oneapi`: ten in SushiBLAS, two in SushiAI, two in
   `source/sushicore/cmake/SushiSyclTarget.cmake`. Every other toolchain takes the last branch,
   which gives each source of a target the device pass. SushiSYCL compiles per source and needs no
   device link, and that branch would hide both.
4. **sushicore names the toolchains in six places.** `ToolchainSelection` has one field per
   toolchain, `COMPONENTS` one row, `ToolchainRegistry` one object, `probe.py` one tuple,
   `download_verifier.py` one entry and `ProvisionSettings` one path. SushiRuntime's CLI keeps a
   second registry beside them, `cli/sushiruntime/toolchains/`.
5. **sushicore reads a name of SushiRuntime.** `SushiSyclTarget.cmake` tests
   `SushiRuntime_SYCL_TOOLCHAIN` and `SushiRuntime::gpu_offload`, so the lowest repository of the
   stack depends on one above it.

## Solution

The toolchain is a choice of the whole build. The CLI where the build starts makes it, and it goes
down with the build to every library below. sushicore holds everything that knows a toolchain by
name, in one Python class and one CMake file per toolchain, and the four repositories ask those
two.

```
sb toolchain                 # lists the toolchains, marks the chosen one, says which are installed
sb toolchain sushisycl       # writes [tool] toolchain in cli/config.local.toml
sb build                     # builds SushiRuntime and SushiBLAS on SushiSYCL, in build/sushisycl-debug
```

`sa`, `se` and `sr` take the same command. `intel-llvm` stays the default.

This page is a proposal the owner asked for on 2026-12-25. Its phases are planned and nothing of it
is built. Three points change a boundary or a public name, so they wait for the owner: sushicore as
the home of the toolchain classes and CMake files, the names `<cli> toolchain`,
`SUSHISTACK_SYCL_TOOLCHAIN` and `SUSHI_SYCL_TOOLCHAIN`, and the narrower meaning of
`SushiBLAS::device_code` in its section below.

**It replaces a recorded decision.** `docs/architecture/OVERVIEW.md` says under `stack_config` that
SushiEngine, SushiAI and SushiBLAS "select no SYCL toolchain of their own", and SushiRuntime's
BUILD_THROUGHPUT refuses to move `cmake/Sycl.cmake` here for that reason. The owner asked for the
choice in all four on 2026-12-25. Phase 2 rewrites that section with the code, and until then it
says what is true.

## Literature review

- **Spack** (Gamblin et al., "The Spack Package Manager: Bringing Order to HPC Software Chaos", SC15,
  [doi:10.1145/2807591.2807623](https://doi.org/10.1145/2807591.2807623),
  [slides](https://tgamblin.github.io/files/Gamblin-Spack-SC15-Talk.pdf)). The compiler is part of a
  package's specification, a hash covers the whole graph of dependencies, and each configuration is
  installed in a folder of its own. Taken: the choice is one property of the graph and part of the
  key. Left out: solving for a compiler per package, since a SYCL build cannot mix two runtimes in
  one process.
- **Intel's IntelSYCL CMake package**
  ([guide](https://www.intel.com/content/www/us/en/docs/dpcpp-cpp-compiler/developer-guide-reference/current/use-cmake-with-the-compiler.html)).
  `add_sycl_to_target()` takes a target and its SYCL sources, and with no sources it compiles all of
  them for the device, which the guide says may cost much compile time. SushiSYCL and SushiRuntime's
  other packages offer the same call. Taken: a target names its device sources, and the toolchain
  decides what that means.
- **CMake toolchain files**
  ([cmake-toolchains](https://cmake.org/cmake/help/latest/manual/cmake-toolchains.7.html)) fix the
  compiler and flags of a whole tree before `project()`. They cannot say which source takes a
  device pass or whether a binary links device code, so they do not replace the CMake contract.

## Design

### How the choice travels

`StackConfig`, which the configuration of all four inherits from, gets the field `toolchain`. The
value comes from the layers every setting has, the
last one winning: the default, `cli/config.toml`, the workspace's `[tool]` table, the module's
`cli/config.local.toml`, the module's variable (`SR_SYCL_TOOLCHAIN`, `SB_SYCL_TOOLCHAIN` and so on)
and `SUSHISTACK_SYCL_TOOLCHAIN`. The last is set by `PackageEnvironment` in a nested build, beside
`SUSHISTACK_CXX`, and by nobody else. So `sr` on its own keeps its own choice, and a SushiRuntime
built for SushiBLAS has SushiBLAS's. The workspace layer already exists, which lets a workspace set
one toolchain for every module in it and needs no workspace on a standalone checkout.

An unknown name stops the command and lists the known ones. SushiRuntime falls back to `intel-llvm`
today, which hides a typing error.

`<cli> toolchain` is a shared command of `command_surface`, moved from `sr`. `doctor` checks the
files of the chosen toolchain, and `setup` installs it.

### One class per toolchain

SushiRuntime's `SyclToolchain` protocol moves here and stands beside `Toolchain`. They stay two,
because installing a toolchain and building with it change for different reasons:

| Protocol | Asked by | Answers |
| --- | --- | --- |
| `Toolchain` | `setup` | The licences and the installation |
| `SyclToolchain` | `build`, `run`, `doctor`, `toolchain` | The compilers, the folders on the search paths, the environment script, the sanitizer flags, the CMake definitions, the identity for the package key, the files and licence texts a product ships |

One table, `K_SYCL_TOOLCHAINS`, pairs the two for each name. `ToolchainSelection` holds a set of
names and keeps its fields as deprecated properties for a release, since SushiHub reads them.
`COMPONENTS`, the rows of `probe.py` and the entries of `download_verifier.py` come from the table.
A fifth toolchain is one class, one row and one CMake file.

### The key and the tree

The key of a library that compiles SYCL holds the toolchain's name and identity beside the
compiler's. The identity is what the class answers: the version and build of the installed SushiSYCL
for `sushisycl`, so a new SushiSYCL rebuilds what was made with the old one, and nothing more for
`intel-llvm`, whose compiler already names it. A library compiles SYCL when its fragment declares an
entry with `provides = "sycl-toolchain"`, as SushiRuntime's does. SushiLog and SushiProfiler declare
none and keep one package for every toolchain of the same compiler. SushiBLAS needs no declaration:
its key contains SushiRuntime's.

A toolchain other than the default is a word in the tree's name, before the features of
TREE_VARIANTS: `build/sushisycl-debug`, `build/sushisycl-distributed-debug`. A configure whose cache
holds another toolchain is refused, as one with another build type is.

### One CMake file per toolchain

`source/sushicore/cmake/sycl_toolchains/<File>.cmake` answers these, and `SushiSyclTarget.cmake` asks
them and compares no name:

| Answer | intel-llvm | oneapi | adaptivecpp | sushisycl |
| --- | --- | --- | --- | --- |
| Can one source of a target take the device pass? | Yes, with its headers beside the compiler | No | No | Yes |
| Does a binary link the device code of its objects? | Yes | Yes | No | No |
| Does the compiler take the options of DPC++'s driver? | Yes | Yes, except `icx-cl` | No | No |
| How is a device spelled, and which are refused? | `nvidia_gpu_sm_86`, `spir64` | The same | `cuda:sm_86` and the other forms of `ACPP_TARGETS` | `nvidia_gpu_sm_86`, `spir64`, `host` |
| Compile these sources for the devices | `-fsycl` on each source | The whole target | The whole target | `add_sycl_to_target(SOURCES)` |
| Link the device code of one module | `-fsycl-link` into one object | With the binary | Nothing | Nothing |
| Which libraries does a program need beside it, and where are they? | `sycl<N>.dll` and the `ur_*` libraries | The same | No Windows package exists, so none is named | `sushisycl.dll` and its backends |

The `oneapi` and `adaptivecpp` columns are read from SushiRuntime's `cmake/sycl/`; phase 4 checks
each cell against a configured target. SushiRuntime's four files are where the new ones start. The
part only SushiRuntime needs, the tests set aside per toolchain, stays there.

The CLI hands CMake `-DSUSHI_SYCL_TOOLCHAIN=<name>`. The devices arrive as an argument of the caller
or in `SUSHI_SYCL_TARGETS`, so sushicore reads no name of SushiRuntime. A package built on another
toolchain than the chosen one stops the configure with both names. The file SushiRuntime installs
for consumers without sushicore, `SushiRuntimeSyclToolchain.cmake`, stays as it is.

`sushi_sycl_target()` and `sushi_sycl_link_device_objects()` keep their names and arguments. On
SushiSYCL `DEVICE_LINK` and the link of a module's device code do nothing, because every object is
finished, and `HOST_HEADERS` gives a unit SushiSYCL's headers and library.

### What each repository changes

| Repository | Change | Its phase |
| --- | --- | --- |
| SushiRuntime | Drops `cli/sushiruntime/toolchains/` and the shared part of `cmake/sycl/` for sushicore's | BUILD_THROUGHPUT |
| SushiBLAS | Drops its ten comparisons and `SushiBLASSyclHeaders.cmake`, a second copy of the search in `SushiSyclCompiler.cmake`; its presets name devices once and each toolchain spells or refuses them | BUILD_THROUGHPUT |
| SushiAI | Drops `SA_SYCL_PER_SOURCE` and calls `sushi_sycl_target()` | BUILD_THROUGHPUT |
| SushiEngine | Takes the command; its list of redistributed files and licence texts comes from the toolchain. Its CMake already calls the shared functions, and its lane without SYCL stays as it is | BUILD_AND_TEST |

**`SushiBLAS::device_code` keeps its options and loses its role as a switch.** It carries compile and
link options, and SushiSYCL needs a launcher on the target too, which an interface target cannot
hand over. SushiAI tests for the target today to learn whether it may compile per source. It will ask
the toolchain, and take the device list from SushiBLAS's package. The target stays for consumers on
a toolchain with DPC++'s driver and carries nothing on the others.

### Order

sushicore releases phases 1 to 4 first, then SushiRuntime, SushiBLAS, SushiAI and SushiEngine move,
each on a released version of the one below. SushiSYCL's own release has to exist before `setup` can
install it; until then `sushisycl_root` names an installed package, as in SushiRuntime today. The
builds and test runs of each repository on SushiSYCL are phases 2 to 5 of SushiSYCL's FIRST_RELEASE.

### Alternatives set aside

- **SushiRuntime stays the one that chooses.** The head repositories would keep reading the choice
  out of a package that was built before they could state it, which is points 1 and 2 of the problem.
- **A copy of SushiRuntime's registry in each CLI.** Four copies of one table.
- **One setting in the workspace alone.** A standalone checkout has no workspace. The workspace can
  set the value, and a module does not need it to.
- **One tree that is reconfigured.** Every object changes with the toolchain, so each switch would
  build everything again, both ways.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | One table of toolchains in sushicore, sushisycl among its rows, read by setup, doctor, the download pins and the selection. Done when: a test adds an invented toolchain as one row and all four take it without another edit | planned |
| 2 | The setting toolchain in StackConfig and the command <cli> toolchain in command_surface, SUSHISTACK_SYCL_TOOLCHAIN for nested builds, and a tree of its own per toolchain. Done when: the CLI tests of a chain of three stand-in libraries show one choice in every configure line | planned |
| 3 | The toolchain in the package key. Done when: intel-llvm and sushisycl give sushiruntime two keys and sushilog one, whether the choice came from a file, the environment or the command | planned |
| 4 | One CMake file per toolchain behind sushi_sycl_target() and sushi_sycl_link_device_objects(). Done when: neither function holds a toolchain's name and the CMake tests configure a target of each kind for every toolchain | planned |

## Open questions

- **Which other variables change a SushiRuntime package?** The key ignores the environment, so an
  `SR_CUDA_ARCH` or `SR_GPU_BACKEND` set there may have the same fault as `SR_SYCL_TOOLCHAIN`. Whether
  each reaches CMake from the environment was not checked. If one does, the fragment names the
  variables and the key holds their values.
- **Does SushiHub get `hub toolchain <name>`?** The workspace layer would carry it to every module.
  One command fewer to run in each repository, against a second way to set the same value.
- **When does the default move from `intel-llvm` to `sushisycl`?** Not before SushiSYCL's
  FIRST_RELEASE criteria hold in every consumer, and then by the owner's decision.

