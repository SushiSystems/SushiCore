# GPU toolkit selection: the hardware picks the release

**Status:** Open — phases 1, 2 and 4 built, phase 5 planned
**About:** Setup installs what each graphics card of this machine needs to run SYCL kernels, on Windows and on Linux, with the CUDA or ROCm release chosen from the card.
**Modules:** none

## Problem

The estate pinned CUDA 12.6.3 on every machine, for one reason: CUDA 13 dropped
Pascal (`sm_6x`), and the owner develops on a Pascal card, so a newer toolkit broke that build
at the ptxas link step. The pin kept Pascal working, but it also held every newer card back
and tied the whole estate to one machine. On Linux it needed an apt repository clamped to
`ubuntu2404`, and on Windows an installer that asked for administrator rights.

The aim of the estate is to depend on hardware as little as possible. Writing a version into
the code is the opposite of that.

An installed toolkit does not reach a card by itself. A build has to find it, the compiler has to
read its device libraries, and a program has to load the Unified Runtime adapter and the runtime the
adapter opens. For AMD on Windows a developer did that by hand, with `sr build --rocm` and three
variables, and on Linux the adapter build looked for its result in the folder Windows uses.

## Solution

The toolkit release a machine gets is chosen from its own cards and driver. No release number is
written in the code. `setup` installs it for every maker with a device at `build` or above, puts
what the compiler and the SYCL runtime need into the toolchain's own folders, and every build and run
gets the toolkit from the build environment. No command has an option for it.

| Card | What setup brings | What the machine has to have |
| --- | --- | --- |
| NVIDIA | CUDA, and the CUDA adapter in the toolchain | The display driver |
| AMD | ROCm, the HIP adapter and the device libraries in the toolchain | The display driver; on Linux the kernel's `amdgpu` |
| Intel | Nothing on Windows; the Level Zero driver packages of the distribution on Linux | The display driver |

The table is that of `intel-llvm`. The other toolchains take no adapter, and `sushisycl` takes no CUDA
([SYCL_TOOLCHAINS](../SYCL_TOOLCHAINS/README.md)).

[DEVICE_SELECTION](../DEVICE_SELECTION/README.md) holds the levels. Where nobody chose one, every card
counts, and a GPU inside a processor counts where it is the only GPU.

### A toolkit that is already here

A CUDA or ROCm somebody installed by hand or from the distribution stays in use when it serves every
architecture kernels are compiled for. `setup` then says so, downloads nothing, asks for no licence
and writes no variable, even where the vendor publishes a newer release. It serves them under the
conditions a download has to meet: the driver runs the CUDA release and its nvcc builds for each
card, or the ROCm holds the device library of each. A CUDA also has to be whole: the packages of some
distributions spread `nvvm/libdevice` and the headers over the system, where neither the SYCL compiler
nor the adapter build finds them. A toolkit that does not serve is named, left where it is, and a
release is installed beside it. A release `setup` installed itself is chosen again when the
cards or the driver change. An override goes before both.

### CUDA: the rule

The release installed is the newest one NVIDIA publishes that meets two conditions:

1. The driver runs it. `nvidia-smi` prints the newest CUDA version the driver supports, and a
   toolkit newer than that builds code the machine cannot run.
2. Its compiler builds for every card in the machine. The installer asks nvcc itself, with
   `nvcc --list-gpu-arch`, so no table of which release supports which architecture is kept
   here.

No CUDA version is written anywhere in the code. When NVIDIA publishes CUDA 14 the rule sees it
the same day, and when a card goes into or comes out of the machine the choice changes with it.

### ROCm: the rule

AMD publishes ROCm as SDK tarballs at `repo.amd.com/rocm/tarball/`, one per release and per
family of cards: `therock-dist-linux-gfx110X-all-7.13.0.tar.gz`. A family name is an ISA
pattern in which `X` stands for any character, and an optional variant such as `-all` or
`-dgpu`. The tarball installed is the one of the newest release whose family covers every AMD
card in the machine. When several families cover them, the one with the fewest wildcards wins,
then a family without a variant, then `-all`. When no family covers them all, the weakest card is
left out and the question asked again, and `setup` names the cards the tarball has no libraries for. A
processor with a small GPU beside a large card then still gets the toolkit of the card.

The display driver names the cards, so nothing has to be installed to read them. On Linux each agent
under `/sys/class/kfd/kfd/topology/nodes` reports a `gfx_target_version`, which spells the ISA (110003
is `gfx1103`), and a `simd_count`, which orders the cards by strength. On Windows the driver's OpenCL
names each device by its ISA and states its compute units. A child process asks it, because a driver
that crashes then takes the child down and not `setup`.

### ROCm: the device libraries

A kernel for an AMD card is linked with bitcode that AMD ships in ROCm. The bitcode of a new release is
written by a newer LLVM than the one of the SYCL compiler, which cannot read it. The device libraries
therefore come apart from the toolkit: the newest package of AMD's apt repository whose own compiler
is no newer than ours. They are data and the same for every system, so Windows takes them from the
Debian package too. `clang` looks in its resource folder before it looks in any toolkit, so they are
installed there and no build names a path.

### What it changes for the user

- CUDA and ROCm need no administrator rights, on Windows or on Linux. The Level Zero packages for an Intel
  card on Linux come through the distribution's package manager, which does.
- Releases sit side by side. A system-wide CUDA is left alone. Where it does not serve the cards, the
  user's `CUDA_PATH` points past it, and it stays the fallback when no release can be installed.
- The second run on the same hardware does not go to the network.
- `SUSHISYSTEMS_CUDA_RELEASE=12.6` installs the newest 12.6 release in place of the choice.
  Use it when a build has to target a card that is not in the machine.

## Literature review

None.

## Design

### The shared flow

`gpu/chosen_toolkit_locator.py` holds the one flow every vendor follows. It takes the
architectures kernels are compiled for and keeps a toolkit of the user's own that serves them. Else it
reuses the release recorded for them or chooses one, installs it under `<home>/<vendor>`, and
names the root in the vendor's variable for this process and in the user's variables.
`gpu/toolkit_vendor.py` is the `ToolkitVendor` protocol each vendor answers: what the
driver says of them, which release fits them, whether a toolkit on the disk serves them, how to
install a release and what a toolkit root looks like. The question whether something has to be
installed is `locate_for()`; the licence step, the table of `setup` and `<cli> devices` ask it too, so
none of them can expect a download that does not come. The locator never names a vendor. Adding one adds a vendor file and a spec, and changes nothing
else.

### CUDA: how it works

| Step | Module | What it does |
| --- | --- | --- |
| Hardware | `gpu/cuda_hardware.py` | Reads each card's compute capability and the driver's CUDA ceiling from `nvidia-smi` |
| Index | `gpu/cuda_redist.py`, `cuda_release.py` | Lists the `redistrib_<version>.json` files under NVIDIA's `compute/cuda/redist/` and reads the archives and SHA-256 of one release |
| Choice | `gpu/cuda_selection.py` | Walks the majors from newest to oldest and asks the newest release of each major which architectures it builds for |
| Install | `gpu/cuda_toolkit_installer.py` | Downloads `cuda_nvcc`, `cuda_cudart` and `cuda_nvml_dev`, plus `cuda_crt`, `libnvvm` and `cuda_cccl` when the release publishes them, checks each one's SHA-256 and merges them into `<home>/cuda/<release>` |
| Toolkit on the disk | `gpu/cuda_toolkit.py` | Asks an nvcc for its release and what it builds for |
| Vendor | `gpu/cuda_vendor.py` | Answers the `ToolkitVendor` protocol with the modules above |
| Spec | `gpu/cuda.py` | The backend spec, with a `ChosenToolkitLocator` over `CudaVendor` |

Only the newest release of each major is asked, because NVIDIA removes an architecture only in
a major release. A minor release can deprecate one but does not remove it. Each question
downloads one nvcc archive of about 30 MB, so a Pascal machine pays for two of them on its first
run and nothing after that. The archive of the release that gets chosen is kept and reused by
the install.

The merged folder has the same layout as a full install: `bin/nvcc`, `nvvm/libdevice`,
`include/cuda.h` and, on Windows, `lib/x64/cuda.lib`. SushiRuntime's locator reads `CUDA_PATH`
first on both platforms, and the Unified Runtime adapter build is given the same root.

The first run on Windows meets the 260-character path limit inside `cuda_cccl`, so the installer
unpacks through the `\\?\` extended-length form.

### ROCm: how it works

| Step | Module | What it does |
| --- | --- | --- |
| Hardware on Linux | `gpu/amd_hardware.py` | Reads each card's ISA and strength from the kfd topology |
| Hardware on Windows | `gpu/amd_opencl_hardware.py`, `opencl_gpu.py`, `opencl_gpu_program.py`, `opencl_library.py` | Reads the same from the driver's OpenCL, in a child process |
| Index | `gpu/rocm_tarball_index.py`, `rocm_package.py` | Reads the tarball names from AMD's listing and matches a family against an ISA |
| Choice | `gpu/rocm_selection.py` | Picks the newest tarball whose family covers the most cards, from the strongest on |
| Install | `gpu/rocm_toolkit_installer.py` | Downloads the tarball and unpacks it into `<home>/rocm/<release>-<family>`; its top level is the ROCm root |
| Toolkit on the disk | `gpu/rocm_toolkit.py` | Lists the ISAs a ROCm holds a device library of |
| Vendor | `gpu/rocm_vendor.py` | Answers the `ToolkitVendor` protocol, with `ROCM_PATH` and `SUSHISYSTEMS_ROCM_RELEASE` |
| Device libraries | `gpu/rocm_device_library_index.py`, `rocm_device_libraries.py`, `deb_archive.py` | Finds the package the compiler reads, checks its SHA-256 and unpacks the bitcode and its licence into the toolchain |
| Spec | `gpu/rocm.py` | The backend spec, with a locator for each system |

intel/llvm ships no HIP adapter for Windows, and builds one from its sources there. The Unified
Runtime loader looks for `ur_adapter_hip.dll` in its own folder, so the adapter goes into the toolchain's
`bin`, as the CUDA adapter does, and no variable names it. On Linux the libraries go into `lib`.

### What a backend spec states

Everything a maker needs is in its `GpuBackendSpec`, and the steps loop over the specs.

| Field | Read by |
| --- | --- |
| `locator` | The GPU stage, which installs the toolkit |
| `linux_packages` | The GPU stage, which installs them first through the distribution's package manager; `packages/apt_names.py` holds their names on Fedora, Arch and openSUSE |
| `adapter_*` | `gpu/adapter_builder.py`, which builds the Unified Runtime adapter |
| `toolchain_parts` | `gpu/provisioning.py`, which installs each `ToolchainPart` the toolchain lacks |
| `licence` | The GPU stage, which asks for consent before it installs the toolkit; CUDA states one |
| `environment` | `build_env.py`, which adds the toolkit's variables and folders to every build and run, behind what the caller has |

A part that fails is a warning, and the build goes on without that card.

### Cards of several makers

A machine with an RTX 3080 and an RX 9060 XT, both on, gets both toolkits, and one build carries kernels for both.
`StackConfig.kernel_targets()` names what such a build compiles for, `amd:gfx1200;nvidia:sm_86`
([DEVICE_SELECTION](../DEVICE_SELECTION/README.md#build)). The text is a part of the package key of every
library that compiles SYCL, and of the configure stamp of SushiRuntime's own tree. A package made before
the second card came has no kernels for it, so it is not taken again. A driver update changes nothing.

### The choice file

`<home>/<vendor>/choice.json` holds one object, written by `gpu/toolkit_choice_file.py`:

```json
{"format": 1, "fingerprint": "sm=89;driver=13.1", "platform": "windows-x86_64", "release": "13.1.2"}
```

The fingerprint lists every card's architecture and the driver's CUDA ceiling. A file of
another `format`, or one that does not parse, counts as absent: the choice is made again and the
file is rewritten.

### Limits

- AMD publishes no digest for its tarballs, so a ROCm download is trusted on HTTPS alone. Each
  tarball is about 5 GB.
- A family's variant is not read. `gfx110X-dgpu` may leave out the APU `gfx1103` that its
  pattern matches; when a release offers both, `-all` is preferred, but a release that offers
  only `-dgpu` is taken for an APU too.
- Cards that no single family covers, such as RDNA2 and RDNA3 together, get the ROCm of the
  strongest one. HIP and the kernels a project compiles run on the others too; AMD's own libraries,
  such as rocBLAS, do not.
- Debian stable and Ubuntu before 24.04 carry no Level Zero driver for Intel cards. `setup` says so,
  and the card needs Intel's own packages there.
- A Linux user outside the groups `render` and `video` cannot open an AMD or Intel card. `setup`
  does not change groups.
- On `intel-llvm` and `oneapi` the CPU is a SYCL device only where an OpenCL driver runs on it. `setup`
  fetches Intel's from PyPI where none does and a fragment pins `intel-opencl-rt`. Only programs a CLI
  starts see a fetched driver.
- The choice sees the devices of the machine and the architectures a person added, as
  `sb devices sm_61 build` does. An `SR_CUDA_ARCH` that names another one needs the override.
- The first run needs the network. Without it the toolkit already in use stays in use, and
  without one of those the build takes the CPU path.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | The shared locator, the CUDA rule and its installer | built |
| 2 | The ROCm rule and installer, Linux only | built |
| 3 | Real builds on hardware: `sr` against CUDA 13, on the Pascal machine with 12.9 and on an AMD card under Linux; the owner keeps these runs outside the repository | withdrawn |
| 4 | Every maker on Windows and Linux with no option: ROCm on Windows, the device libraries and the adapter in the toolchain, the toolkits in the build environment, Intel's driver packages. Done when: the tests pass on both systems | built |
| 5 | A machine set up from nothing. Done when: `setup`, a build and a benchmark reach an AMD card on Windows and on Linux, and an Intel card on Linux, with no variable set by hand | planned |

### Work

<!-- work:begin -->
No open work.
<!-- work:end -->

## Open questions

- Do the intel/llvm SYCL toolchain and the Unified Runtime CUDA adapter build against a 13.x
  toolkit? CUDA 13 changed parts of the driver API, so this is the first thing to check on
  hardware. Answered by the owner's own run, outside the repository.
