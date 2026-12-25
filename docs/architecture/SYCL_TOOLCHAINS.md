# The SYCL toolchains

**Describes:** `source/sushicore/provision/toolchains/building/intel_llvm.py`, `source/sushicore/provision/toolchains/building/adaptive_cpp.py`, `source/sushicore/provision/toolchains/building/one_api.py`, `source/sushicore/provision/toolchains/building/sushi_sycl.py`, `source/sushicore/provision/toolchains/building/llvm_bundle.py`, `source/sushicore/provision/toolchains/building/sanitizer_flags.py`

What a CLI is told about each SYCL toolchain, and why the answers are what they are. The
[design topic](../design/SYCL_TOOLCHAINS/README.md) says how the choice travels between the modules and
what the CMake file of each toolchain answers; [the CMake modules](../../source/sushicore/cmake/README.md)
list the functions a build calls.

## The four toolchains

| Name | Compiler of a source with a kernel | Found through | Installed by `setup` |
| --- | --- | --- | --- |
| `intel-llvm` | The bundle's `clang++` | `llvm_root`, else a bundle below a dependency root | Yes |
| `adaptivecpp` | `acpp` | `acpp_exe`, else a dependency root or `PATH` | Yes |
| `oneapi` | `icpx`, on Windows `icx-cl` | `icx_compiler`, else the installer's folder or `PATH`; `oneapi_root` names the folder of its setvars script | Yes |
| `sushisycl` | `sushisycl++` of an installed package | `sushisycl_root`, else `toolchains/sushisycl` below a dependency root | No, so the advice names the setting |

SushiSYCL is a package and no host compiler: `sushisycl++` compiles the sources that hold kernels, and
the `clang++` of the intel/llvm bundle every other one. CMake gets the package as `SushiSYCL_DIR`, and
its `bin` folder goes on `PATH`, where the library loads its backends from.

A configured prefix of SushiSYCL is the only one read. Falling back to another install would compile
kernels with a package nobody named.

A run needs the libraries its tree was linked against, so the search paths of a tree's environment
come from the `SushiSYCL_DIR` of its CMake cache when no setting and no install names a package.
Every other question about the toolchain still answers that it is not installed. `sr test` therefore
finds `sushisycl.dll` in a shell that never set `SR_SUSHISYCL_ROOT`.

## The environment of a build

A parent process cannot source `setvars.sh` or call `vcvars64.bat` and keep the result, so
`StackBuildEnv` runs the script in a child shell, keeps the environment it leaves and gives it to every
subprocess. The snapshot is cached in the tree under a key that holds the toolchain and the path of
its script. The folders a toolchain names are added after the snapshot is read, on every run.

`oneapi` alone names a script on Linux. Sourcing setvars for another toolchain puts oneAPI's library
folder in front of `LD_LIBRARY_PATH`; the program then loads oneAPI's SYCL library and its loader of
Unified Runtime beside the bundle's CUDA adapter, and the two versions crash while SYCL looks for
devices.

On Windows the environment of a toolchain that compiles with the bundle holds the
`lib/clang/*/lib/windows` folder of compiler-rt, sanitized build or not. AddressSanitizer's run time is a
DLL in it, and a program that cannot find it stops with a bare "DLL not found". The folder holds
nothing but compiler-rt.

## The sanitizer flags

`sanitizer_flags` gives the AddressSanitizer flags of the compiler that builds, and `of_compiler` of the
registry says whose compiler that is, so a substitute takes its own flags. `oneapi` names substitutes,
the `acpp` on `PATH` and then the bundle's `clang++`, because the device pass of `icpx` warns of every sanitizer
flag. With neither installed, `host_pass_only` gives each flag to the host pass of `icpx`. A `clang++`
found on `PATH` alone is passed over: a system clang has no SYCL.

A clang++ on Windows takes three flags its Linux driver does not.

`-Xarch_host`. `-fsycl` compiles a source once for the host and once for the device, and
AddressSanitizer exists for the host alone. Unqualified, the flag draws `-Woption-ignored` from the
device pass, which `-Werror` turns into a failure of the first source. `-Wno-option-ignored` does not
help, since a target's own `-Werror` follows `CMAKE_CXX_FLAGS` on the command line.

`_DISABLE_STL_ANNOTATION`. MSVC's standard library links `stl_asan.lib` for the annotations of its
containers, and that library comes with the "C++ AddressSanitizer" component of Visual Studio, which
the Build Tools leave out. Without the annotations an overflow inside the capacity of a container is
not found; heap, stack and use-after-free errors are. The macro covers every container. One macro per
container broke the link when MSVC 14.51 began to annotate `std::optional`.

`-fsanitize-address-use-after-return=never`. The detection of use after return moves locals into a fake
stack, and for the MSVC ABI the compiler then writes exception tables the unwinder of the C run time
cannot read: a throw from inside a catch handler faults in the unwinder before it reaches a handler, at
`-O0` too. The reports of the fake stack are off unless
`ASAN_OPTIONS` asks for them, so nothing a default run reports is lost.

Linux unwinds with the tables of the Itanium ABI and keeps the detection.
