# Device selection

**Status:** Open — phases 3, 5-7 to be verified
**About:** One choice of the devices of a machine: what is installed, compiled for, computed on and shared, for every repository that compiles SYCL
**Modules:** `source/sushicore/devices/`

## Problem

A machine can hold several devices a kernel runs on: a GeForce, a Radeon, the GPU inside the
processor and the processor itself. Four questions are asked about each of them. Before this topic four
places answered:

| Question | Who answered | What a person could say |
| --- | --- | --- |
| Is its toolkit installed? | `setup` in sushicore | All of them, or none with `--no-gpu` |
| Are kernels compiled for it? | SushiRuntime's `cmake/gpu`, SushiBLAS's `SB_SYCL_TARGETS` | A compiler target in SushiBLAS, `SR_AMD_ARCH` in the environment; nothing in `sr build`. The list of SushiBLAS did not reach the SushiRuntime package below it |
| Does a program compute on it? | `RuntimeConfig::devices` in SushiRuntime | A class: no CPU, no GPU. Not one card of two |
| Does it take part in shared work? | `Runtime::set_work_sharing()` | On or off for all of them |

The answers could contradict each other. A card could have a toolkit and no kernels. The first two
questions have one answer now (phases 1 to 4); the last two still have the answers of the table. SushiAI
and SushiEngine pass no answer on, so a person who runs a trainer or a game cannot choose at all.

A tensor or a task that names no device goes to device 0. The order of the devices follows
`DeviceKey`: the backend, then a hardware id. An Intel GPU inside a processor is a Level Zero device,
and that backend sorts before CUDA, so it comes before the GeForce beside it.

## Solution

A person says one thing about a device, its **level**, and says it once per machine. Setup, build,
run and work sharing read the same level.

Setup and the build do so today. SushiRuntime does not: a program computes on every device it holds
kernels for, `use` and `share` do no more than `build`, and `main` moves no work. Phases 5 to 7 change that.

| Level | Toolkit installed | Kernels compiled | A program computes on it | It takes shared work |
| --- | --- | --- | --- | --- |
| `off` | no | no | no | no |
| `build` | yes | yes | no | no |
| `use` | yes | yes | yes | no |
| `share` | yes | yes | yes | yes, in a program that turns sharing on |

Each level includes the one above it in the table, so a device that computes without kernels cannot
be written down. One device is also the **main** one, device 0, where work that names no device goes.

```
sb devices                      # lists the devices, their levels and what each level still needs
sb devices 3080 main            # work that names no device goes to this card
sb devices 9060 use             # computes when a program names it, takes no shared work
sb devices integrated share     # adds the GPU inside the processor
sb devices gfx1200 build        # compiles for a card this machine does not have
sb devices 9060 auto            # forgets the choice for one device; `sb devices auto` forgets all
```

`sr`, `sa`, `se`, `sy` and `hub` take the same command. In a terminal, `sb devices --choose` opens a
picker with one row per device, like the one of `hub install --customize`.

**Nobody has to choose.** Without a choice the automatic rule holds:

- Every graphics card and the processor are at `share`.
- A GPU inside a processor is `off` beside a graphics card and at `share` where it is the only GPU. This
  is the owner's ruling: such a GPU is there for whoever asks for it.
- The main device is a graphics card before a GPU inside a processor, and that before the processor.
  Among several cards it is the one with the most memory. Memory is the one figure that every driver
  states in the same unit; units of computation are not comparable between makers.

A choice is kept for the devices it names. A card that is put in later follows the automatic rule, and
one that is taken out keeps its choice for when it returns.

`--no-gpu` is gone. `SUSHI_DEVICES=cpu` in the environment does the same for a CI job, and for the build and
the run after `setup` too.

## Literature review

- **CUDA** ([environment variables](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/environment-variables.html)).
  `CUDA_VISIBLE_DEVICES` lists cards by number or by UUID, and the first digits of a UUID are enough
  when they name one card. `CUDA_DEVICE_ORDER` puts the fastest card first unless told otherwise.
  Taken: a short text that has to fit one card, an order in which device 0 is a sensible default, and a
  list that a program cannot widen. Left out: numbers, which change when a card is added.
- **DPC++** ([environment variables](https://intel.github.io/llvm/EnvironmentVariables.html)).
  `ONEAPI_DEVICE_SELECTOR` accepts and discards devices by backend and number for one process. It is the
  one way today to hide a card from our programs. Left out as the mechanism: it belongs to one of the
  four toolchains, it names no card, and a hidden device cannot be at `use` and out of the sharing.
- **Windows** ([DXGI_GPU_PREFERENCE](https://learn.microsoft.com/en-us/windows/win32/api/dxgi1_6/ne-dxgi1_6-dxgi_gpu_preference))
  tells a GPU inside a processor from a graphics card, and a program asks for one of the two kinds.
  Taken: the kind is what the automatic rule looks at. Left out: that each program decides alone.
- **Blender** ([system preferences](https://docs.blender.org/manual/en/dev/editors/preferences/system.html))
  keeps the choice of render devices in the preferences of the person, not in the scene. Taken: the
  choice belongs to the machine and to its user, and no project file carries it.

## Design

### Where the choice is, and who wins

The choice is the file `devices.txt` in `~/.sushisystems`. It is there for every person and program of
the machine account, also where the dependency root is elsewhere or does not exist, since a program
runs on machines that never built one. sushicore writes it; sushicore and SushiRuntime read it.

| From weak to strong | Said by | Holds for |
| --- | --- | --- |
| The automatic rule | nobody | every device without a choice |
| `devices.txt` | `<cli> devices` | this user on this machine |
| `SUSHI_DEVICES`, or with phase 7 `--device` of `run`, `test`, `bench` | the person who starts it | one command and what it starts |

`SUSHI_DEVICES` is a list of names, `3080,9060`. Those devices are at `share`, the first is the main one
and the rest are `off`. The words `auto` and `all` stand for the automatic rule and for every device.

A program can narrow what it gets and never widen it. A game with a menu of its own shows the devices
that are not `off` and passes its choice on. So `off` means off in every program.

A nested build hands the targets of the first command down in `SUSHISTACK_GPUS`, as it does with the
toolchain ([SYCL_TOOLCHAINS](../SYCL_TOOLCHAINS/README.md)). Once a program reads the variable, two
commands have to set it themselves, which neither does yet: `test` to `auto`, so a person's choice changes
no test result, and `report collect` to `all`, because a report that leaves a device out hides what it is
for.

### Naming a device

A name is a maker (`nvidia`, `amd`, `intel`), a kind (`integrated`, `cpu`), an architecture (`gfx1200`,
`sm_86`), a part of the device's name (`3080`), its address on the bus or the start of its id. A
name that ends with the word wins, so `3080` is the RTX 3080 beside an RTX 3080 Ti. A level goes to every device the
name fits, so `nvidia off` is one command for two cards. `main` needs a name that fits one device, and
the error lists the ones it fits. An architecture no device has is taken at `build` alone.

### The file

```
format_version 1

device
kind card
maker nvidia
name NVIDIA GeForce RTX 3080
architecture sm_86
memory_bytes 10737418240
uuid 00112233445566778899aabbccddeeff
pci 0000:01:00.0
level share
main
end

architecture_only amd gfx1200
```

A `device` block holds one device a person chose a level for, and `architecture_only` a card to compile
for that the machine does not have. The lines have the form of SushiRuntime's device profile file, a
word and its value, whose reader is a few lines in any language. JSON or TOML would need a reader the
runtime cannot count on: SushiProfiler has one of JSON, and a SushiRuntime without SushiProfiler is a
build it supports.

A block says what the maker's driver says and no `DeviceKey` of SushiRuntime, whose text starts with
the backend. sushicore would have to know which backend serves a card on which toolchain to write one.

A record belongs to a GPU of the same maker when the UUID is the same, else when the PCI address is,
else when the name is; the first of these that both sides know decides. On the test machine
`nvidia-smi` and SYCL give one UUID for the GeForce. For the Radeon, SYCL's HIP backend gives a UUID made
of digits as text, so sushicore writes none and the PCI address decides: the driver's OpenCL and HIP both
give bus 17. The kind is not compared, since two drivers can disagree on whether a GPU is inside the
processor. A record of the processor belongs to the processor whatever its name is, since each OpenCL
driver spells it in its own way.

sushicore owns the format and is its one writer. A set of sample files with the expected levels is in
sushicore, and the tests of both readers run through it, so the two cannot drift apart. A reader that
meets a newer `format_version` says so once and uses the automatic rule.

### The parts in sushicore

A new package `sushicore.devices` owns the list, the levels and the file. It installs nothing and
compiles nothing.

| Part | Does |
| --- | --- |
| `MachineDevice` | One device: maker, kind, name, architecture, memory, ids |
| `DeviceSource` | Port that lists the devices of the machine. One adapter per maker, beside its `GPUBackendSpec`; it asks the driver, and the display adapters where the driver is missing |
| `DeviceName` | Fits a word a person typed to devices |
| `SelectionRule` | Gives each device its level and the main one: the automatic rule, the choice over it, the names of one run, or every device |
| `ChoiceStore` | Port that reads and writes the choice: the file, and an in-memory one for tests |
| `DeviceSelection` | The devices with their final levels; what everything else asks |
| `SelectionReader` | Takes the strongest choice there is and gives the `DeviceSelection` |
| `ChoiceEditor` | Makes one change to a choice, for the command and the picker |
| `DeviceChooser` | The service behind `<cli> devices`, as `ToolchainChooser` is for `toolchain` |
| `DevicePicker` | Port that asks a person for every device at once: in the terminal, and in memory for tests |
| `DeviceToolkits` | Port that tells what kernels for one maker's GPUs need: a name, the folder of one that serves them, the folder of one that does not, and a cost, as a `MakerToolkit` |

`provision/registered_toolkits.py` answers `DeviceToolkits` from the registry of GPU backends, and
`provision/toolchain_toolkits.py` puts the tools the chosen toolchain brings before them. The chooser,
the build and the table of `setup` ask the same port, so they cannot name different toolkits.

`provision/machine_devices.py` puts the adapters, the file and the variable together for this machine.
On the test machine that takes 0.6 s, most of it for the OpenCL drivers, which are asked in a process of
their own.

`setup`, the build and the picker ask `DeviceSelection` and hold no rule of their own.
`SR_GPU_SKIP_INTEGRATED` counts only in a configure without `sr`, which probes for itself. The GPU row of the component picker and the
functions that chose a maker from adapter names are gone.

### Setup

`setup` installs the toolkit of each maker that has a device at `build` or above, for the architectures
of those devices. A maker whose tools the chosen toolchain brings itself is left out
([SYCL_TOOLCHAINS](../SYCL_TOOLCHAINS/README.md)). A release is chosen for them and for no other card of the machine, and a toolkit the
user installed that serves them stays
([GPU_TOOLKIT_SELECTION](../GPU_TOOLKIT_SELECTION/README.md#a-toolkit-that-is-already-here)). The table of `setup`
has a row for each GPU:

| Component | Status | Detail |
| --- | --- | --- |
| NVIDIA GeForce RTX 3080 | OK | share; the CUDA toolkit in `<home>/cuda/13.5` |
| AMD Radeon RX 9060 XT | MISSING | share; needs ROCm, a download of about 5 GB; `sb devices 9060 off` leaves it out |
| AMD Radeon Graphics | NOT NEEDED | off, inside the processor; `sb devices integrated share` adds it |

A CLI without a `devices` command names none. A module that declares nothing `gpu_only` has no such row,
and asks no driver unless it pins NVIDIA's tools. An architecture at `build` that no device here has gets the toolkit of its maker,
and with no driver to set a limit the newest release that compiles for it is taken.

It asks nothing, so an unattended run needs no option. A card whose level falls to `off` keeps its
toolkit on the disk, and the command prints the folder and its size; it deletes nothing.

### Build

`targets_of()` gives the `KernelTargets` of a build: the architectures at `build` or above that a toolkit
here serves, each asked for alone, so a card newer than the toolkit does not take the kernels of
another away. What no toolkit serves is left out, and the build names it in a warning. An Intel GPU and
the processor have no target, since they run the SPIR-V image every build holds.

`sr` hands them to SushiRuntime's CMake as `SR_MACHINE_CUDA_ARCH` and `SR_MACHINE_AMD_ARCH`, which stand in
for the probe of each vendor; an empty one means that no GPU of the maker is served. `SR_CUDA_ARCH` and
`SR_AMD_ARCH` stay the statement of a person and outrank them. The difference shows when the compiler
does not know a card: one of the machine costs a warning, one a person stated stops the configure. A
configure without the CLI probes for itself. SushiBLAS, SushiAI and SushiEngine take the targets from
the SushiRuntime package, so one choice reaches all four.

The text of the targets, such as `amd:gfx1200;nvidia:sm_86` or `none`, is part of the key of a package and
goes down to the build of that package as `SUSHISTACK_GPUS`, where it outranks the choice. The package
holds what its key says, even when somebody changes a level while it is built. A changed choice is
another package, so the next build compiles every kernel again. `<cli> devices` says so when a level
crosses `build`, and points to `build` as the level that keeps the kernels.

`SB_SYCL_TARGETS` and the presets stay for packages and CI jobs, which compile for cards of other
machines. A kit for a friend is one of them. [BUILD_PURPOSE](../BUILD_PURPOSE/README.md)
says which commands build for them.

### Run

This section is the plan of phases 5 and 6. SushiRuntime reads the choice when a runtime is created.

| Part | Change |
| --- | --- |
| `device_choice` | A new internal module of the foundation tier: the rules, the reader of `devices.txt` and the names, the same as the ones here and tested on the same samples. It includes no SYCL header; `topology` describes the devices to it and takes the levels back |
| `DeviceChoiceSource` | Its port that gives the rule in force: the variable, then the file. Tests and the in-memory form pass a rule |
| `DeviceDescription` | Holds the level. `integrated`, which only the memory code reads today, says that a GPU is inside the processor |
| `HardwareDiscovery` | Drops the devices at `off` and `build`, and puts the main one first |
| `RuntimeConfig` | Takes a list of devices the program narrows itself to |
| `Runtime::available_devices()` | Lists the devices as `AvailableDevice` values, with their levels and whether the program holds kernels for them, before a runtime exists, for a menu |
| Partitioner | Gives parts to devices at `share` alone. A device at `use` stays in the problem as a home of buffers, so work placed on it still runs there |
| `Runtime::set_work_sharing()` | Takes a list that narrows the sharing for this program |

The choice is applied above SYCL, so it is the same on every toolchain. The rule that drops a device the
program holds no kernel for stays as it is, and its log line names the level and the build command.

`device_choice` reads the environment, so `process_environment` moves from the extension tier to the
foundation tier. A worker of a cluster does not send the levels of its devices: that takes a new version of
the protocol, which is the owner's to decide.

When the choice leaves nothing to run on, `create()` returns an error that names the file or the variable.
It does not fall back to a device the person turned off.

### What each repository changes

The rows of SushiRuntime and SushiAI are open, as are the list of SushiBLAS, the names for `--device` and
the settings of SushiEngine.

| Repository | Change |
| --- | --- |
| sushicore | `sushicore.devices`, the command, setup, the key, `--device` |
| SushiRuntime | The table above |
| SushiBLAS | `sb devices`; `Engine::set_work_sharing()` passes the list on; the benchmarks and the report take names |
| SushiAI | The training file, which already states `work_sharing`, states devices too; `sa train --device` |
| SushiEngine | `RuntimeOptions` takes the list; the editor and the player show the devices in their settings |
| SushiSYCL | `sy` takes the command for the kernels of its tests. The library reads no choice, since SYCL's own device list has to name every device |
| SushiHub | `hub devices`, and `hub install --customize` asks for the devices before the toolchains |

SushiDSP, SushiLog and SushiProfiler compile no kernel and get no command. Their CI jobs dropped
`--no-gpu`, which did nothing for them.

### Set aside

- **Four switches per device**, one for each question. Sixteen combinations, of which four mean
  something.
- **The choice in each repository's settings**, where the toolchain is. A toolchain is a property of a
  build and a card one of the machine: four files would have to agree, and a shipped program has none.
- **An option on every command.** It has to be repeated to be right, and a forgotten one compiles
  everything again.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | sushicore.devices: the list, the names, the automatic rule and devices.txt. Done when the sample files give the expected levels, among them a GeForce beside a Radeon and a Ryzen's GPU, a laptop with an Intel GPU, and a machine with a GPU inside the processor alone | verified |
| 2 | The devices command in every CLI that compiles SYCL and in hub, with the picker. Done when a level set in one repository is listed by the others | verified |
| 3 | Setup installs by level, and --no-gpu is gone. Done when no CI job names it and setup on a machine with two makers installs one toolkit after the other is set to off | built |
| 4 | The build compiles by level, and the choice goes down a nested build and into the package key. Done when a SushiBLAS build and the SushiRuntime package below it hold the same targets | verified |
| 5 | SushiRuntime reads the choice, orders the devices and lists them before a runtime exists. Done when a card at off is in no program and the main card is device 0, on the machine with a GeForce and a Radeon | planned |
| 6 | Only devices at share take parts. Done when a device at use runs the work placed on it and gets no part of a divided operation | planned |
| 7 | SushiAI's training file, SushiEngine's settings, and names for --device in run, test, bench and the report. Done when a trainer and the editor run on a card chosen by name | planned |

## Open questions

- Does SYCL say on every toolchain that a GPU is inside the processor? SushiRuntime asks for
  `info::device::host_unified_memory`, which SYCL 2020 deprecates; its successor is a
  [proposal](https://github.com/intel/llvm/pull/20085). On the test machine AMD's OpenCL, HIP 7 and
  Windows itself say yes for the Radeon in the processor, and the HIP 5 library that is still in the
  Windows folder says no. What DPC++ passes on for that Radeon has not been read yet.
