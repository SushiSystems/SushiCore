# Build throughput

**Status:** Open — phases 5, 6 to be verified
**About:** Shared CMake policy modules, memory-gated admission, compiler caching and header-preserving package installs for every Sushi C++ repository
**Modules:** `source/sushicore/cmake`, `source/sushicore/build_admission.py`, `source/sushicore/build_gate.py`, `source/sushicore/edge_memory.py`, `source/sushicore/memory_need.py`, `source/sushicore/peak_forecast.py`, `source/sushicore/unit_peaks.py`, `source/sushicore/provision/sushi_packages`

## Problem

An audit of all eight SushiStack CMake repositories plus the SushiHub desktop GUI exposes six
systemic build bottlenecks that originate in shared infrastructure rather than any single consumer.
Only SushiEngine includes `source/sushicore/cmake/SushiBuild.cmake`. The other seven libraries and
the desktop GUI maintain hand-rolled, divergent copies of ABI pinning, linker selection, debug-info
flags, sanitizers and SYCL target rules, breaking single-copy build policy (`build-throughput`,
boundary 6).

Inside `source/sushicore/cmake/SushiSyclTarget.cmake`, `HOST_ONLY` disables device compilation yet
still attaches `target_link_options` with `-fsycl`, `-fsycl-targets` and `-O3` to the target. Any
host-only test or tool that links pre-linked shared libraries therefore still runs a full SYCL
device link. At the same time, `_sushi_sycl_device_link_jobs` divides `TOTAL_PHYSICAL_MEMORY` less
1,536 MB by 700 MB and clamps to logical core count. On a 12-thread, 15.1 GB Windows host that
formula emits `-fsycl-max-parallel-link-jobs=12`, spawning twelve concurrent `ptxas -O3` processes
inside a single link while `source/sushicore/build_gate.py` assumes a 1,500 MB default peak for
`device_link` and admits other edges beside it.

Precompiled headers and test batching suffer similar shared gaps.
`source/sushicore/cmake/SushiPrecompiledHeaders.cmake` builds a private precompiled header per
target, so SushiEngine compiles 105 separate identical PCH files (269.5 s in its tiers Debug log).
No shared module exists for unity test batching, opt-in header-self-containment checks or
single-pass vcpkg runtime deployment; consequently zero repositories run unity test batches, three
repositories unconditionally compile hundreds of standalone header-check units in every default and
package build (476 in SushiRuntime Debug, 186 in SushiRuntime package Release), and downstream
repositories pay per-executable `vcpkg z-applocal` post-build hooks.

Finally, `source/sushicore/build_admission.py` wires `ccache` only when found on `PATH` or
configured explicitly, yet `source/sushicore/provision` neither installs nor checks `ccache`, so
every repository on the workstation runs uncached. `source/sushicore/build_gate.py` reserves
8,400 MB for an unmeasured `device_compile` (serializing the first ten device compiles on a 15 GB
machine even when measured peaks sit between 1.2 and 2.8 GB), omits `CMAKE_C_COMPILER_LAUNCHER`,
and hard-blocks device-object caching even after a determinism trial passes. In
`source/sushicore/provision/sushi_packages`, reinstalling a package from a working tree overwrites
byte-identical public headers and triggers ~1,000 unnecessary consumer recompiles.

## Solution

Centralize every cross-repository CMake build policy and launcher capability in `sushicore` so
every Sushi C++ repository opts in through one `include(SushiBuild)` entry point and zero
hand-rolled copies remain.

- Separate `SushiSyclTarget.cmake` into explicit host-header mode (SYCL include path and host
  runtime import library, zero `-fsycl` link options) and device-link mode (for targets that compile
  device sources or link static device archives), and bound default parallel device-link jobs from
  memory shared with `build_gate` rather than raw physical RAM.
- Extend `SushiPrecompiledHeaders.cmake` with `REUSE_FROM` donor targets so targets sharing compile
  flags compile one precompiled header per group.
- Add three focused CMake modules to `source/sushicore/cmake/` and include them from
  `SushiBuild.cmake`: unity test batching (skipping device sources), opt-in standalone header checks
  (defaulting to `OFF`), and single-pass Windows vcpkg runtime staging.
- Calibrate `build_gate.py` initial peak estimates, add the C compiler launcher and an opt-in flag
  for caching deterministic bundled device objects after a trial, and make package installs
  timestamp-preserving when installed header content is byte-identical.
- Provision and verify `ccache` in `sushicore.provision` so every repository caches host compiles by
  default.

## Literature review

- **John Lakos, *Large-Scale C++ Software Design* (Addison-Wesley, 1996).** Physical design
  establishes that build-time scaling is governed by physical link and include boundaries rather
  than logical namespaces. Taken: shared physical policy modules and strict separation between
  compile-time header visibility and link-time code ownership.
- **CMake Reference Documentation: `target_precompile_headers` (`REUSE_FROM`) and `UNITY_BUILD`**
  ([cmake.org](https://cmake.org/cmake/help/latest/command/target_precompile_headers.html)).
  Taken: donor targets for flag-compatible PCH reuse and per-source `SKIP_UNITY_BUILD_INCLUSION` for
  device translation units. Rejected: global `CMAKE_UNITY_BUILD=ON`, which mixes heavy device units
  and library targets with host test suites.
- **Intel oneAPI DPC++ / SYCL Compiler Reference: Device Code Linking and Parallel Link Jobs**
  ([intel.com](https://www.intel.com/content/www/us/en/docs/dpcpp-cpp-compiler/developer-guide-reference/current/fsycl-max-parallel-link-jobs.html)).
  Taken: per-source `-fsycl` compilation with explicit `-fsycl-max-parallel-link-jobs` bounded to
  host memory. Rejected: `-fno-sycl-rdc`, verified broken on intel-llvm because its `<cmath>`
  wrapper declares `SYCL_EXTERNAL` functions.

## Design

### SOLID boundaries across the build infrastructure

Each CMake file under `source/sushicore/cmake/` owns one build concern (Single Responsibility) and
accepts policy parameters without requiring edits to its body (Open/Closed):

1. **`source/sushicore/cmake/SushiSyclTarget.cmake` (Interface Segregation & SRP).**
   - Split the current two-state `HOST_ONLY` / `DEVICE_SOURCES` API into three explicit modes:
     - `HOST_HEADERS`: adds the SYCL system include directory, `SYCL_DISABLE_FSYCL_SYCLHPP_WARNING`
       and the host SYCL runtime import library, and adds zero `-fsycl` link options. Used by host
       executables, tests and libraries that only call into already-linked shared libraries.
     - `DEVICE_LINK`: adds `HOST_HEADERS` plus `PRIVATE` (for `EXECUTABLE`/`SHARED_LIBRARY`) or
       `INTERFACE` (for `STATIC_LIBRARY`/`OBJECT_LIBRARY`) device link options. Used by executables
       that pull device images from static module archives.
     - `sushi_sycl_link_device_objects()`: links the device code of one static module into one host
       object with `-fsycl-link` and gives it to the shared library that holds the module, whose own
       link then carries no `-fsycl`. Used by shared tier libraries, so a change to one module does
       not repeat the device link of the others.
     - `DEVICE_SOURCES <files...>`: compiles named units with `-fsycl` and `-Xarch_device -O3`, and
       attaches device link options only to the owning link boundary.
   - Replace `_sushi_sycl_device_link_jobs` with a conservative default capped at
     `min(4, max(1, cores / 2))` when `SUSHI_SYCL_DEVICE_LINK_JOBS` is unset, and absorb the Windows
     AMD `-fuse-ld=lld` driver workaround currently duplicated in SushiBLAS.
   - Keep `SushiSyclTarget` free of repository names; target overrides arrive through cache entries
     or the interface target a package registers (Dependency Inversion).
2. **`source/sushicore/cmake/SushiPrecompiledHeaders.cmake` (SRP & reuse).**
   - Add an optional `REUSE_FROM <donor_target>` argument to `sushi_precompile_headers`. When set,
     CMake reuses the donor's compiled `.pch` without emitting another precompile edge, while still
     applying `SKIP_PRECOMPILE_HEADERS ON` to `SKIP` (device) sources.
   - Provide a donor creation helper for two standard flag groups per repository: library host units
     and GoogleTest host units.
3. **New shared modules in `source/sushicore/cmake/` (Open/Closed).**
   - Unity test helper: applies `UNITY_BUILD ON` and `UNITY_BUILD_BATCH_SIZE` (default 8) to a test
     target while automatically setting `SKIP_UNITY_BUILD_INCLUSION ON` on any `DEVICE_SOURCES` list.
   - Header-check helper: registers per-header standalone compile units behind a repository option
     defaulting to `OFF`, or under an `EXCLUDE_FROM_ALL` aggregate target, so default and package
     builds pay zero header-check compiles while verification jobs run them on demand.
   - Single-pass vcpkg runtime helper: disables `VCPKG_APPLOCAL_DEPS` before `project()` and emits
     one stamped deployment step per output directory instead of per-executable post-build hooks.
4. **`source/sushicore/build_admission.py` and `source/sushicore/build_gate.py`.**
   - Add `CMAKE_C_COMPILER_LAUNCHER` beside `CMAKE_CXX_COMPILER_LAUNCHER` in `launcher_defines`.
   - Recalibrate `K_DEFAULT_PEAK_MB` (`source/sushicore/peak_forecast.py`) from measured workstation peaks (`device_compile`: 3,200 MB,
     `device_link`: 3,500 MB) so initial builds neither serialize to one job nor over-admit heavy
     device links before ten units are measured.
   - Add an opt-in `--cache-device` launcher flag in `build_gate.py` that allows a repository whose
     determinism trial passed to cache `device_compile` objects in `ccache`, leaving the default
     host-only.
   - Keep the existing `kernel_submission_in` check on every host-only object so an omitted
     `DEVICE_SOURCES` entry fails immediately at compile time.
5. **`source/sushicore/provision/sushi_packages` and `source/sushicore/provision`.**
   - In `package_builder.py` and `PackageMirror`, copy installed headers only when content hashes
     differ so timestamps remain stable across reinstalls.
   - Keep the rules by which a tree decides how its packages are built in one place,
     `package_rules.py`. SushiBLAS and SushiAI each held a copy, and a rule changed in one changed the
     packages of that project alone. A project declares only the names of its libraries.
   - Add a `ccache` provisioning brick and `doctor` check so every SushiStack workstation receives
     `ccache` automatically and warns when a tree's `build_gate.py` path diverges from the active
     `sushicore` install.

### Admission by what the running edges hold

Adding up reserved peaks keeps a machine idle in two ways. Edges seldom peak together: over 132
samples of a SushiEngine Release build the running edges had 3,093 MB reserved and held 685 MB, and a
compile spends 12 to 19 % of its life above 80 % of its peak. A unit never measured was reserved at
twice the largest peak of its kind, so one 4,522 MB test made each of 22 new device units run alone
while the first 19 of them needed 323 to 892 MB.

- `edge_memory.py` reads what each running edge holds, and `memory_need.py` turns that into the memory
  to find free: the largest remaining growth in full, the others at 0.6.
- `peak_forecast.py` takes the nearest measured units in the folder tree as the guide to a new one.
  Over 243 measured device compiles that reserves 2.5 times what they use, against 7.8 before, and is
  too low for 6 %; an edge that goes over its forecast is reserved at more from then on.
- `build_gate.py` keeps the queue and the ledger only. An edge is its process id together with the
  start time of the process. The ledger holds the start times beside the ids, so a gate of an older
  release still reads it while a build runs.

The numbers come from replaying the 3,412 compiles of that build, with their recorded times and peaks
and 79 sampled memory curves, through both versions of the code on 5.8 GB of free memory and 8 jobs:

| Case | Before | After | Lowest free memory, before and after |
| --- | --- | --- | --- |
| 14 modules, each new in turn | 127 min | 68 min | 1,249 MB, 1,249 MB |
| Nothing measured, first 900 compiles | 96 min | 49 min | 2,853 MB, 464 MB |
| Everything measured | 64 min | 59 min | 1,249 MB, 1,249 MB |

With an overlap of 0.25 the replay ran out of memory, and 0.5 left 768 MB free where 0.6 leaves 1,221.
No recorded build has been timed with the new gate yet.

### Toolchains

`SushiSyclTarget.cmake` holds the policy, which units take the device pass and what links device code,
and compares no toolchain's name. How each toolchain does it is in the files of SYCL_TOOLCHAINS, which
also puts the toolchain in the package key.

`sushi_pin_abi()` holds what the MSVC STL needs from every build, an option for one compiler included.
clang++ 23 inlines no function of that STL's `<atomic>` into code without the processor feature `cx16`,
so clang on x64 gets `-mcx16`.

### Alternatives set aside

- **Global `CMAKE_UNITY_BUILD=ON` in `SushiBuildPolicy.cmake`.** Rejected because device units grow
  in peak memory when batched and library targets lose incremental locality; batching belongs on
  host test targets explicitly.
- **Disabling relocatable device code (`-fno-sycl-rdc`).** Rejected because intel-llvm's device
  `<cmath>` declares `SYCL_EXTERNAL` functions and fails to compile without RDC.
- **Replacing `build_gate.py` with static Ninja pools.** Rejected because measured device unit peaks
  span 400 MB to 2,826 MB; a fixed pool either starves cores or spills to the page file.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | Split SushiSyclTarget host-header mode from device linking and bound parallel link jobs against available memory | verified |
| 2 | Add REUSE_FROM donor support to SushiPrecompiledHeaders so flag-compatible targets compile one PCH | verified |
| 3 | Add SushiUnityBuild, SushiHeaderChecks and SushiVcpkgRuntime modules to SushiBuild | verified |
| 4 | Tune build_gate peak defaults, add C compiler launcher and opt-in device object caching, and preserve unchanged header timestamps in package_builder | verified |
| 5 | Add ccache provisioning and verification to sushicore provision and hub doctor. Missing: setup installs no ccache on Windows, and no check names a tree whose gate is another installation's | building |
| 6 | Admit edges by what the running ones hold and forecast unmeasured units from the units near them | built |

## Open questions

- **A heavy first unit.** While nothing near it is measured, a unit far above the forecast can take
  free memory under the reserve: to 464 MB for seconds in the replay. Stopping the youngest edge and
  running it again later would prevent that at the price of lost work; decide once a real build shows it.
- **Python startup floor in `build_gate.py`.** Spawning a Python interpreter per edge adds ~80–180 ms
  per compile, which becomes measurable on cache hits and small host units. Measure whether a
  lightweight resident gate or direct `ccache` front-end check is worth the added process lifecycle
  complexity once `ccache` is active across the stack.
- **Shared vs. per-repository `ccache` directory.** Keeping `build/ccache` per checkout isolates
  repos and cleans with `build/`, whereas a workspace-shared cache survives tree cleans and hits
  across identical third-party or header builds. Decide whether workspace-level `CCACHE_DIR` should
  be the default when `hub` manages the workspace.
- **Shared CTest sharding helper in `sushicore/cmake/`.** Five repositories duplicate ~150 lines of
  size-prefix sharding CMake functions; decide whether to consolidate them into `SushiTestSizes.cmake`
  in a follow-up phase.
