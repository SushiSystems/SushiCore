# SYCL toolchains

**Status:** Open — phases 1 to 4 verified; phase 5 planned
**About:** One choice of SYCL toolchain for a whole build: the table of toolchains, the command that selects one, and what the choice changes in packages, trees and CMake
**Modules:** `source/sushicore/provision/toolchains`, `source/sushicore/cmake/sycl_toolchains`

## Problem

Four repositories compile SYCL: SushiRuntime, SushiBLAS, SushiAI and SushiEngine. A choice that only
one of them can make, or that each makes on its own, breaks a program in ways the build does not
show. The sources of 2026-12-25 showed five:

1. **One repository's local file decides for the others.** A nested build of SushiRuntime that reads
   its own `cli/config.local.toml` builds SushiBLAS on whatever was tried in SushiRuntime last, and
   nothing in SushiBLAS says so.
2. **A key without the toolchain gives one package for two.** `intel-llvm` and `sushisycl` compile
   host code with the same `clang++`, so the compiler's identity cannot tell them apart, and a
   consumer links a SushiRuntime of the other SYCL runtime.
3. **A comparison by name hides what a toolchain can do.** Where the CMake asks for `intel-llvm`,
   every other toolchain takes the last branch, which gives each source of a target the device pass.
   SushiSYCL compiles per source and needs no device link, and that branch hides both.
4. **A toolchain named in six places is forgotten in one.** The selection, the setup components, the
   installers, the probe, the download pins and the settings each had a row of their own.
5. **A name of SushiRuntime in sushicore** makes the lowest repository of the stack depend on one
   above it.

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

`sa`, `se` and `sr` take the same command. `sushisycl` is the default.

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

`StackConfig`, which the configuration of all four inherits from, has the field `toolchain`. The value
comes from the layers every setting has, the last one winning: the default, `cli/config.toml`, the
workspace's `[tool]` table, the module's `cli/config.local.toml`, the module's variable
(`SR_SYCL_TOOLCHAIN`, `SB_SYCL_TOOLCHAIN` and so on) and `SUSHISTACK_SYCL_TOOLCHAIN`.

The last is set by `PackageEnvironment` in a nested build, beside `SUSHISTACK_CXX`, and by nobody else:
a value found in the environment of the first CLI is removed. The settings that name the toolchain's
files go down with it as `SUSHISTACK_SYCL_<FIELD>`, since a library's own file may name another
install. So `sr` on its own keeps its own choice, and a SushiRuntime built for SushiBLAS has
SushiBLAS's. `nested_build` holds both directions, the variables and the fields they are read into.

The workspace layer lets a workspace set one toolchain for every module in it, and a standalone
checkout needs none.

The default is `sushisycl`, by the owner's decision of 2026-12-31, when SushiSYCL v0.1.0 was out. It is
the first row of the table in Python, and `SUSHI_SYCL_DEFAULT_TOOLCHAIN` in CMake, where a `clang++` with no
stated toolchain still means `intel-llvm`: a plain configure with DPC++'s compiler keeps its meaning.

An unknown name stops the command and lists the known ones. Falling back to the default would hide a
typing error behind a build on another SYCL runtime.

`<cli> toolchain` is a shared command of `command_surface`; `ToolchainChooser` is the service behind it
in every module. `doctor` checks the files of the chosen toolchain, and `setup` installs it.

### One class per toolchain

Installing a toolchain and building with it change for different reasons, so each has a protocol of
its own:

| Protocol | Asked by | Answers |
| --- | --- | --- |
| `Toolchain` | `setup` | The licences, the installation, and what the toolchain needs of a GPU's toolkit and of an OpenCL driver for the processor |
| `SyclToolchain` | `build`, `run`, `doctor`, `toolchain` | The compilers, the folders on the search paths, the environment script, the sanitizer flags, the CMake definitions, the settings that name its files, the identity for the package key |

One table, `DEFAULT_REGISTRY` in `provision/toolchains/registry.py`, pairs the two for each name. The
components of `setup`, the probe, the checks, the download pins and the selection read it. A fifth
toolchain is its two classes, one row and its CMake files; `tests/provision/toolchains/test_registry/test_new_row.py`
adds an invented one that way.

A `SyclToolchain` reads the disk, `PATH` and the settings through the `ToolchainSearch` it is handed, so
its rules are tested without an installed compiler.

### The key and the tree

The key of a library that compiles SYCL holds the toolchain's name and identity beside the
compiler's. The identity is what the class answers: the version and build of the installed SushiSYCL
for `sushisycl`, so a new SushiSYCL rebuilds what was made with the old one, and nothing more for
`intel-llvm`, whose compiler already names it. A library compiles SYCL when its fragment, or that of a
library below it, declares an entry with `provides = "sycl-toolchain"`, as SushiRuntime's does. SushiLog
and SushiProfiler declare none and keep one package for every toolchain of the same compiler.

A build may also read a variable that no part of the key shows: SushiRuntime takes the AMD
architecture from `SR_AMD_ARCH`. The fragment names such variables in `build_environment`, and the key
holds the set ones with their values. The key does not read every variable, since the search path of
one shell would then rebuild the packages of another.

The toolchain is the first word of the tree's name, as [TREE_VARIANTS](../TREE_VARIANTS/README.md) says:
`build/sushisycl-debug`, `build/intel-llvm-debug-distributed`. A configure whose cache
holds another toolchain is refused, as one with another build type is.

### One CMake file per toolchain

`source/sushicore/cmake/sycl_toolchains/<File>.cmake` answers these, and `SushiSyclTarget.cmake` asks
them and compares no name:

| Answer | `intel-llvm` | `oneapi` | `adaptivecpp` | `sushisycl` |
| --- | --- | --- | --- | --- |
| Can one source of a target take the device pass? | Yes, with its headers beside the compiler | No | No | Yes |
| Can the sources named for the devices read the header another target precompiles? | No | No | No | Yes, that of a target compiled for the devices as a whole |
| Does a binary link the device code of its objects? | Yes | Yes | No | No |
| Does the compiler take the options of DPC++'s driver? | Yes | Yes, except `icx-cl` | No | No |
| How is a device spelled, and which are refused? | `nvidia_gpu_sm_86`, `spir64` | The same | `cuda:sm_86` and the other forms of `ACPP_TARGETS` | `nvidia_gpu_sm_86`, `spir64`, `host` |
| How many images does a list of NVIDIA cards get? | One, for the oldest | The same | One each | One each |
| Does the compiler know a device? | Its driver is asked with `-###`, which compiles nothing | The same | Not known before a compile, so yes | `sm_70` and newer, `gfx10` and newer, `spir64`, the CPU |
| Does it compile for an NVIDIA GPU without a CUDA toolkit? | No | No | No | Yes, with the files `setup` fetches |
| Which devices reach the GPUs a project is not tuned for? | `spir64`, one NVIDIA card and every Radeon from `gfx1010` to `gfx1201` the compiler names, as [BUILD_PURPOSE](../BUILD_PURPOSE/README.md) says | The same | The CPU's, whose code is finished at run time for every GPU | `spir64`, the PTX of one NVIDIA card and one entry per Radeon family |
| Compile these sources for the devices | `-fsycl` on each source | The whole target | The whole target | `add_sycl_to_target(SOURCES)`, behind the memory gate |
| Link the device code of one module | `-fsycl-link` into one object | With the binary | Nothing | Nothing |
| Which libraries does a program need beside it, and where are they? | `sycl<N>.dll` and the `ur_*` libraries | The same | No Windows package exists, so none is named | `sushisycl.dll` and its backends |

`tests/test_cmake_modules/test_sushi_sycl_toolchains.py` checks the cells against a target of each kind,
configured for every toolchain. The tests a repository sets aside for a toolchain are that
repository's.

**A list of NVIDIA cards becomes one image on DPC++.** Its CUDA adapter loads the first NVPTX image it
is handed and compares no architecture, and the order of a kernel's images is not defined. A program
with an image for `sm_61` and one for `sm_86` can therefore hand a GTX 1080 the code of an RTX 3080.
One image for the oldest card runs on all of them, because the image holds PTX too and the driver
compiles that for a newer card. The newer card then runs no kernel tuned for its own architecture.
An architecture the compiler has no name for, such as `sm_120` of the RTX 50 cards, takes the newest
name below it for the same reason. SushiSYCL writes the architecture on every image and matches it
with the card, so there each card has its own.

An AMD code object runs on its own ISA alone and has no such fallback. A repository asks
`sushi_sycl_takes_device()` first and leaves a card out when the compiler does not know its ISA.

A repository that builds for the GPUs whose toolkit it finds asks `sushi_sycl_brings_gpu_tools()` as
well. SushiSYCL compiles for an NVIDIA GPU with `ptxas` and libdevice, which `setup` fetches, so a
search for `nvcc` would leave the card out on a machine that has all it needs.

Intel's compiler can take one source at a time as `intel-llvm`'s does: same driver, headers beside it.
`oneapi` answers no because the CMake package of Intel's compiler puts `-fsycl` on the target every
library links, so each unit of each consumer compiles for the devices. Phase 5 gives `oneapi` the
target `intel-llvm` has and leaves Intel's package out. It changes what a SushiRuntime package
installs for `oneapi` consumers, and it is planned until the owner takes it.

The CLI hands CMake `-DSUSHI_SYCL_TOOLCHAIN=<name>`. A configure without it takes the toolchain of the
packages it found, else the one its compiler belongs to.

A package registers itself, so sushicore names none: its config file appends `<Package>=<toolchain>` to
the global property `SUSHI_SYCL_PACKAGES` and puts the interface target that carries its devices in
`SUSHI_SYCL_DEVICES_OF`. A package built on another toolchain than the chosen one stops the configure
with both names. `SUSHI_SYCL_TARGETS` replaces the devices of the packages.

`sycl_toolchains/package/<File>.cmake` gives `IntelSYCL::SYCL_CXX` and `add_sycl_to_target()`, and uses no
function of sushicore. The target carries the headers and the SYCL library, so a program without a
kernel compiles and links for the host. SushiRuntime builds with the file and installs a copy, and a
consumer without sushicore gets what the library was built with.

On Windows `intel-llvm` names the import library of the C runtime before `sycl.lib`, in this target and
in `HOST_HEADERS`. `sycl.lib` exports a `DllMain`, and `lld-link` takes a symbol from the first library
on the line that has it. A shared library that starts with SYCL's `DllMain` shuts SYCL down for the
whole program when it is unloaded.

On SushiSYCL `DEVICE_LINK` and the link of a module's device code do nothing, because every object is
finished, and `HOST_HEADERS` gives a unit SushiSYCL's headers and library. AdaptiveCpp's package reads
its devices once, when it is found, so the library that publishes the devices does so first. There
`SUSHI_SYCL_TARGETS` reaches the package through `sushi_toolchain_bootstrap()`.

### What each repository changes

| Repository | Change | Its phase |
| --- | --- | --- |
| SushiRuntime | Takes its toolchain classes and `cmake/sycl/` from sushicore and registers its package | BUILD_THROUGHPUT |
| SushiBLAS | Asks the toolchain where it compared names; its presets name devices once and each toolchain spells or refuses them | BUILD_THROUGHPUT |
| SushiAI | Calls `sushi_sycl_target()` in place of a policy of its own | BUILD_THROUGHPUT |
| SushiEngine | Takes the command; its list of redistributed files and licence texts comes from the toolchain. Its CMake already calls the shared functions, and its lane without SYCL stays as it is | BUILD_AND_TEST |

**`SushiBLAS::device_code` keeps its options and loses its role as a switch.** It carries compile and
link options, and SushiSYCL needs a launcher on the target too, which an interface target cannot
hand over. A consumer asks `sushi_sycl_per_source()` whether one source can take the device pass, and
hands the target to `sushi_sycl_target(OPTIONS_OF)`. The target stays for consumers on a toolchain with
DPC++'s driver and carries nothing on the others.

### Order

sushicore releases phases 1 to 4 first, then SushiRuntime, SushiBLAS, SushiAI and SushiEngine move,
each on a released version of the one below. The
builds and test runs of each repository on SushiSYCL are phases 2 to 5 of SushiSYCL's FIRST_RELEASE.

### What setup installs

**Ruling: `setup` installs the package of SushiSYCL's release and builds nothing.** A source build
needs a C++26 compiler and SushiLog on every consumer's machine (SushiSYCL's COMPILATION).

**Ruling: a toolchain states what it needs of a GPU's toolkit.** `own_tools` holds the tools its own
install brings, by the maker whose GPUs it compiles for with them, and `loads_adapters` says whether its
programs reach a GPU through DPC++'s adapters. The GPU stage reads both and knows no toolchain. For the
processor `opencl_processor` says whether a run fetches Intel's OpenCL driver, which SushiSYCL and
AdaptiveCpp never load.
SushiSYCL needs 22 MB of CUDA, so a machine on it is spared the toolkit. A build, the table of `setup`
and the devices command ask the same entry where those tools are (`toolchain_toolkits.py`), so a card
is compiled for on a machine that never had a CUDA toolkit.

**Ruling: the choice is installed, and one that renews itself on every setup.** Another member of the
group does not satisfy it: a machine with oneAPI alone has no compiler for a build on `intel-llvm`.
`renews` marks a toolchain whose install compares the machine with the pin, which costs nothing when
they agree. It is true for SushiSYCL, whose releases follow the consumers', and false for the bundles
of several hundred megabytes, which `--refresh-toolchains` renews.

**Ruling: the intel/llvm pin is a release and no nightly.** SushiSYCL compiles through the bundle's
clang++, and a nightly, built with LLVM's assertions, takes 1.4 to 1.6 times as long on a source with
many kernels (SushiSYCL's COMPILE_SPEED). v7.2.1 holds clang 23, the oldest SushiSYCL takes.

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
| 1 | One table of toolchains in sushicore, sushisycl among its rows, read by setup, doctor, the download pins and the selection. Done when: a test adds an invented toolchain as one row and all four take it without another edit | verified |
| 2 | The setting toolchain in StackConfig and the command <cli> toolchain in command_surface, SUSHISTACK_SYCL_TOOLCHAIN for nested builds, and a tree of its own per toolchain. Done when: the CLI tests of a chain of three stand-in libraries show one choice in every configure line | verified |
| 3 | The toolchain in the package key. Done when: intel-llvm and sushisycl give sushiruntime two keys and sushilog one, whether the choice came from a file, the environment or the command | verified |
| 4 | One CMake file per toolchain behind sushi_sycl_target() and sushi_sycl_link_device_objects(). Done when: neither function holds a toolchain's name and the CMake tests configure a target of each kind for every toolchain | verified |
| 5 | One source at a time on oneapi, with icpx. Done when: the answer about one source is yes for oneapi, its kernel-free units compile without -fsycl, and the medium tests of SushiRuntime pass on oneapi in CI | planned |

## Open questions

- **Does SushiHub get `hub toolchain <name>`?** The workspace layer would carry it to every module.
  One command fewer to run in each repository, against a second way to set the same value.

