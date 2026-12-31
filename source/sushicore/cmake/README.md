# sushicore/cmake

The build policy and the CMake helpers every Sushi C++ repository shares, shipped in the wheel.
`CMakeDriver.configure` puts this folder on `CMAKE_MODULE_PATH` on every configure, so a
repository writes `include(SushiBuild)` and calls what it needs. Including it defines functions
and creates nothing, so it may come before `project()`. The functions need CMake 3.29 or later.

```cmake
cmake_minimum_required(VERSION 3.29)
include(SushiBuild)
sushi_toolchain_bootstrap()
project(SushiExample LANGUAGES CXX)
sushi_build_policy()
sushi_pin_abi()
sushi_sanitizers(sushiexample)
```

## What it owns

| Function | File | Does |
| --- | --- | --- |
| `sushi_toolchain_bootstrap()`, `sushi_vcpkg_toolchain()`, `sushi_default_compiler()` | `SushiToolchain.cmake` | Before `project()`: on a Windows host, point `CMAKE_TOOLCHAIN_FILE` at the vcpkg tree `VCPKG_ROOT` names; select the toolchain `SUSHI_SYCL_TOOLCHAIN` names, or take the `clang++` on the search path when it is empty and the configure names no compiler |
| `sushi_build_policy()` | `SushiBuildPolicy.cmake` | After `project()`: link with lld through `CMAKE_LINKER_TYPE LLD` wherever CMake knows lld for the compiler and a link with it works, else keep the toolchain's linker; write `compile_commands.json`, and give Debug host code `-gline-tables-only` on clang |
| `sushi_build_gate(<out> [CACHE_OPTION <option>])` | `SushiBuildGate.cmake` | Give the launcher of the memory gate, for a driver that has to run behind it as a whole; empty in a tree without the gate. `<option>` is the one the driver takes the compiler cache by |
| `sushi_pin_abi()` | `SushiAbiPinning.cmake` | After `project()`: the release C runtime `MultiThreadedDLL` in every build type, a Debug consumer mapped to the Release build of an imported target, and for the MSVC STL `_ITERATOR_DEBUG_LEVEL=0` and, with clang on x64, `-mcx16`, without which clang++ 23 inlines no function of `<atomic>` |
| `sushi_precompile_headers(<target> [EXTRA <header>...] [REUSE_FROM <donor>] [SKIP <source>...])`, `sushi_precompile_headers_donor(<target> [EXTRA <header>...] [LINK ...] [DEFINITIONS ...] [INCLUDES ...] [VISIBILITY_HIDDEN] [PIC])` | `SushiPrecompiledHeaders.cmake` | Precompile the common standard headers, in the target itself or once in a donor target that others name with `REUSE_FROM`, which takes no `EXTRA`; `SKIP` sources are left out |
| `sushi_unity_tests(<target> [BATCH_SIZE <n>] [SKIP <source>...])` | `SushiUnityBuild.cmake` | Batch pure-host test translation units (default 8) while keeping `SKIP` (device) sources out of unity batches |
| `sushi_header_checks(TARGET <name> INCLUDE_ROOT <dir> [OPTION <var>] ...)` | `SushiHeaderChecks.cmake` | Compile every public header on its own, to show it includes what it needs; with `OPTION`, only when that variable is true |
| `sushi_vcpkg_disable_applocal()`, `sushi_vcpkg_deploy_runtime([ROOT <dir>])` | `SushiVcpkgRuntime.cmake` | Disable per-target vcpkg applocal post-build hooks and deploy release vcpkg DLLs once per binary via a stamp |
| `sushi_tier_libraries(PREFIX <prefix> MACRO_PREFIX <macro> TIERS <tier>... [HEADER_FOLDER <folder>])` | `SushiTierLibraries.cmake` | Declare the tiers, lowest first, and create the shared library `<prefix>_<tier>_tier` and the export header of each |
| `sushi_tier_module(<target> <tier>)` | `SushiTierLibraries.cmake` | Make a STATIC or INTERFACE module part of its tier's library |
| `sushi_tier_link(<target> <PUBLIC\|PRIVATE\|INTERFACE> <item>...)` | `SushiTierLibraries.cmake` | Link a target with every tier module among the items resolved to its headers or its tier's library |
| `sushi_tier_archives(<target>...)` | `SushiTierLibraries.cmake` | Mark a target, such as a test or a probe, to link the archives of the tier modules it reaches, each whole on Windows, and no tier library |
| `sushi_tier_export_header(<name> <building define>)` | `SushiTierLibraries.cmake` | Write the export header of a shared library outside the tiers |
| `sushi_sanitizers(<prefix> [OPTION <name>])` | `SushiSanitizers.cmake` | Create the INTERFACE target `<prefix>_sanitizers` from the comma-separated cache entry `<PREFIX>_SANITIZE` |
| `sushi_sycl_target(<target> [DEVICE_SOURCES <source>... [PRECOMPILED_FROM <donor>]] [HOST_HEADERS] [DEVICE_LINK] [HOST_ONLY] [OPTIONS_OF <interface target>])`, `sushi_sycl_device_options(<out_compile> <out_link>)`, `sushi_sycl_source_options(<out> <option>...)` | `SushiSyclTarget.cmake` | Apply the SYCL policy. With no keyword every unit compiles for the device. `DEVICE_SOURCES` compiles only the named units for it, and `PRECOMPILED_FROM` has them read the header `<donor>` precompiles where `sushi_sycl_precompiles_kernels()` says they can; `<donor>` compiles for the devices as a whole. `DEVICE_LINK`, which `HOST_ONLY` also means, compiles none and links the device code of static libraries, and `HOST_HEADERS` gives only the headers and the host runtime |
| `sushi_sycl_link_device_objects(<library> MODULE <module> [DEVICE_SOURCES <source>...])` | `SushiSyclTarget.cmake` | Link the device code of one static module once, on its own, and give the object to the shared library that holds the module, which then links for the host alone |
| `sushi_sycl_per_source(<out>)`, `sushi_sycl_precompiles_kernels(<out>)`, `sushi_sycl_takes_driver_options(<out>)`, `sushi_sycl_names_cuda_arch(<out>)` | `SushiSyclTarget.cmake` | Tell whether one source of a target can take the device pass, whether the `DEVICE_SOURCES` of a target can read the header another target precompiles, whether the compiler takes the options of DPC++'s driver, and whether an NVIDIA pass defines `__SYCL_CUDA_ARCH__` |
| `sushi_sycl_takes_device(<out> <device>)`, `sushi_sycl_brings_gpu_tools(<out> <device>)`, `sushi_sycl_portable_devices(<out> [<tuned device>...])`, `sushi_sycl_spell_devices(<out> <device>...)` | `SushiSyclTarget.cmake` | Tell whether the chosen compiler knows a device and whether it compiles for it without a toolkit of the GPU's maker, name the devices a build for any machine compiles for beside the cards a project is tuned for, and name the images it makes for a list of devices: one for every NVIDIA card of the list on DPC++, one each on SushiSYCL |
| `sushi_sycl_publish_devices(<out> <interface target> DEVICES <device>... [OPTIONS ...] [BUILD_OPTIONS ...] [PRECISE_FP32])` | `SushiSyclTarget.cmake` | State the devices kernels are compiled for, on an interface target consumers link or in the toolchain's own variable |
| `sushi_sycl_runtime_files(<out_patterns> <out_optional> <out_folder>)` | `SushiSyclTarget.cmake` | Name the run-time libraries of the toolchain and their folder, for an install |
| `sushi_sycl_select_toolchain()`, `sushi_sycl_require_toolchain()`, `sushi_sycl_toolchain_of(<out> <compiler>)`, `sushi_sycl_load_package()`, `sushi_sycl_package_file(<out>)` | `SushiSyclToolchains.cmake` | Choose the toolchain before `project()` or at first need, name the one a compiler belongs to, and give a build or its consumers `IntelSYCL::SYCL_CXX` and `add_sycl_to_target()` |
| `sushi_check_test_sizes(<target> SOURCES <source>... [SUITE_REGEX <regex>])` | `SushiTestSizes.cmake`, `SushiCheckTestSizes.cmake` | Fail the build of a test program that declares a GoogleTest suite whose name carries no size |
| `sushi_test_support(<target>)` | `SushiTestSupport.cmake` | Put the package's test support headers, `tolerance.hpp` among them, on the target's include path, so a test writes `#include "tolerance.hpp"` and no repository holds a copy |
| `sushi_sycl_include_dir(<out>)`, `sushi_sycl_host_runtime_lib(<out>)`, `sushi_compiler_is_sycl(<out>)`, `sushi_host_flags(<out> <flag>...)` | `SushiSyclCompiler.cmake` | Find the SYCL headers and host runtime import library beside the compiler, and wrap a flag in `-Xarch_host` for a SYCL compiler |

`SushiBuild.cmake` includes every file but `SushiCheckTestSizes.cmake`, the script the test-size
step runs with `cmake -P`. Each file opens with `include_guard(GLOBAL)`, and each function refuses
an argument it does not know.

## Tests

`tests/test_cmake_modules/` configures the fixture projects in its `fixtures/` folder with these modules on the
module path and reads the outcome from the configure output, `build.ninja` and
`compile_commands.json`. A test skips when the machine lacks CMake 3.29, Ninja or a C++ compiler,
and on Windows when no developer environment set `LIB`.

## No option to leave the policy

The build policy, the precompiled headers and the tier libraries have no option that turns them
off. A tree that builds is a tree under the policy, so a configure never picks between two shapes
that only one of them tests. CMake 3.29 is the floor because `CMAKE_LINKER_TYPE` is read from 3.29;
`sushi_build_policy()` stops an older configure with that reason.

A precompiled header hides a missing `#include`: a unit compiles from the header's declarations
rather than its own. With no option to build without one, no build of a tree finds a missing
include in a target that takes the precompiled header.

## The tier libraries

Each tier is one shared library that holds its static modules, linked whole, and hands the
headers of all its modules to the targets that link it. A tier library links the tier below it
publicly, so a target that links one tier reaches every tier beneath. A static module compiles
with `<PREFIX>_BUILDING_<TIER>_TIER`, which makes `<MACRO>_<TIER>_API` export, and with hidden
visibility, so a symbol leaves its library only through the mark. An explicit instantiation
declaration takes `<MACRO>_<TIER>_EXTERN_TEMPLATE_API` instead: no mark inside the library on
Windows, where the explicit instantiation definition carries the export, and the import outside.

A static module compiles its own sources with `-Wall -Wextra`, `/W4` through the MSVC front end.
`SUSHI_TIER_WARNINGS_AS_ERRORS`, off by default, makes each of those warnings fail the compile.
`sushi_tier_warnings(<target>)` gives the same warnings to a target outside the tiers, such as the
donor of a precompiled header that modules reuse, whose options have to equal theirs.

Every link to a module goes through `sushi_tier_link`, which resolves it when it is declared: a
module of the target's own tier is kept for its headers only, through `$<COMPILE_ONLY>`, and a
module of another tier becomes that tier's library. The code of a module therefore exists once
in the process. A module that links a module of a higher tier is refused. A module's PUBLIC and
INTERFACE links that are not tier modules are handed to the targets of its tier library too, for
their link.

No pass at the end of the configure rewrites the links, so a module comes and goes with its own
calls and touches no other target. The order it asks: a module is declared with
`sushi_tier_module` before any target links it. `sushi_tier_link` records each item that names no
target yet, and `sushi_tier_module` stops the configure when it is given a module of that name,
naming the targets that linked it too early.

Both resolutions are made for the target that finally links. A target that `sushi_tier_archives`
marked (the property `SUSHI_TIER_ARCHIVES`) links every tier module it reaches as that module's
own archive and links no tier library. A program inside the tree, such as a test or a probe,
reaches internal modules the tier libraries do not export, so it links this way. On Windows the
objects of a module archive were compiled for their tier library, so a reference to another tier's
symbol is an import, and a linker binds an import to a definition in the program only once that
definition's object is loaded; an import alone loads none. There each static module links through the link
feature `SUSHI_WHOLE_ARCHIVE`, which `sushi_tier_libraries` defines: the archive stays a plain item
of the library list, so a SYCL driver sees it and links its device code and a long line still goes
to a response file, and `/WHOLEARCHIVE:<archive>` loads it whole. Elsewhere the archives link as
they are. A program the tree ships, and any unmarked target, links the tier
libraries as above.

The tier library takes no SYCL policy of its own. A tier whose modules compile device code takes
each such module's device object, one `sushi_sycl_link_device_objects(<prefix>_<tier>_tier MODULE
<module>)` per module.

## Sanitizers and SYCL

A SYCL compiler is icpx or icx, or a clang that ships the header sycl/sycl.hpp beside it, as the
intel/llvm build does. On one, `-gline-tables-only` and every sanitizer compile flag pass through
`-Xarch_host`, since the device pass rejects them or has no sanitizer runtime for every device.
On any other compiler the flags are passed as they are.

`SUSHI_SYCL_TOOLCHAIN` names the toolchain: `intel-llvm`, `adaptivecpp`, `oneapi` or `sushisycl`. Each has
one file in `sycl_toolchains/`, which answers the questions listed at the top of
`SushiSyclToolchains.cmake`, and one in `sycl_toolchains/package/`, which a library installs for its
consumers. No other file compares a toolchain's name. A configure without the variable follows the
packages it found, else its compiler, where a `clang++` counts as `intel-llvm`, and else takes
`sushisycl`, so find the package that brings SYCL before the first `sushi_sycl_target`.
A consumer compiles its kernels for the devices of the library it found, unless it names others.
AdaptiveCpp's package compiles every unit for the devices it was found with, so a device stated after
that stops the configure, which names the `-DACPP_TARGETS` to pass. A build that calls
`sushi_toolchain_bootstrap()` before `project()` can name it in `-DSUSHI_SYCL_TARGETS`.

A package tells these modules about itself in its config file:

```cmake
set_property(GLOBAL APPEND PROPERTY SUSHI_SYCL_PACKAGES "SushiRuntime=intel-llvm")
set_property(GLOBAL PROPERTY SUSHI_SYCL_DEVICES_OF SushiRuntime::gpu_offload)
```

Where one source can take the device pass, on `intel-llvm` and `sushisycl`, a target that names
DEVICE_SOURCES compiles those units for the device and the others for the host, with the SYCL
headers on the include path. Elsewhere it compiles every unit for the device. A target that gives no
keyword does so everywhere. With DPC++'s driver the device optimisation level is `-O3` in every build
type, so a Debug test program does not run its kernels unoptimised, and a static library hands its
device link options to the targets that link it, where the device link runs, unless that target
takes device objects.

`sushi_sycl_link_device_objects` runs the compiler with `-fsycl-link` over the objects of a
module's device units and writes `<module>_device.obj` (`.o` off Windows) in the build folder of
the `CMakeLists.txt` that makes the call. A change to a module then repeats the device link of that module and of no other. The
device code of a module is complete on its own, so a kernel cannot call a `SYCL_EXTERNAL` function
that another module defines. A toolchain that cannot link a module alone makes no device object, and
the library takes `DEVICE_LINK`. The Linux link has not been run yet.

`SUSHI_SYCL_DEVICE_FLAGS` reaches the device compile and the device link,
`SUSHI_SYCL_DEVICE_LINK_FLAGS` the link alone.
