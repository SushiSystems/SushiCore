# Build purpose

**Status:** Open — phases 2-4 to be verified
**About:** Whether what a build makes stays on this machine or is given away, and the commands that give it away
**Modules:** `source/sushicore/build_purpose/`

## Problem

A build has one of two purposes. Somebody works on the machine and wants the shortest build, or a
program goes to people whose machines nobody has seen. In the sources of 2026-12-26 no CLI had a word
for that, and each repository had found a part of the difference on its own:

| Repository | What says that a build is given away |
| --- | --- |
| SushiBLAS | The preset `release-all`, which compiles for 28 targets, typed by hand |
| SushiBLAS, SushiAI | `SB_NATIVE_ARCH` and `SA_NATIVE_ARCH`, which tie a binary to this processor and must stay off |
| SushiDSP | `SUSHIDSP_DISTRIBUTION`, which leaves out the ASIO SDK and the profiler and pins the libraries |

SushiDSP turned its switch on in the plain Release tree, the one a person works in, and had to turn it
off again there.

The command that makes the result had the same fault. `package` installs a library that other projects
link, in seven CLIs. In `se` the same word made a game, an editor or a server, and in `sd` an
application with its plugin.

## Solution

The owner decided on 2026-12-26 that a build knows its purpose without being told, that anyone can
override it, and that no CLI is an exception.

| | `this-machine` | `any-machine` |
| --- | --- | --- |
| Meant for | Writing, testing and measuring | What is given away |
| Taken by | `build`, `test`, `run`, `bench`, `setup` | `package`, `ship`, `report kit` |
| Tree | `build/<compiler>-<type>` | `build/<compiler>-<type>-any-machine` |
| Reads a person's own choices | Yes | No, so the same sources give the same result on every machine |
| Something in it cannot be built | Left out, with one line | Stops the configure |

**One word, one meaning.** `package` makes a library that another project links. `ship` makes a program
that a person runs. No CLI gives either word another meaning.

| Command | CLIs |
| --- | --- |
| `package` | `sr`, `sb`, `sa`, `sl`, `sp`, `st`, `sy` |
| `ship` | `se`: a game, the editor, the server. `sd`: the application and its plugin |

## Literature review

None.

## Design

### What a purpose changes

A project reads the purpose from one CMake variable of its own, ON for any machine, and its CMake
files decide what that changes:

| Repository | Variable | What it changes |
| --- | --- | --- |
| `sr`, `sb`, `sa`, and `se` with phase 4 | `SR_ANY_MACHINE`, `SB_ANY_MACHINE`, `SA_ANY_MACHINE`, `SE_ANY_MACHINE` | The SYCL targets: the portable targets of the toolchain and each card the project is tuned for, in place of the devices of this machine ([DEVICE_SELECTION](../DEVICE_SELECTION/README.md)) |
| `sb`, `sa` | the same | `SB_NATIVE_ARCH` and `SA_NATIVE_ARCH` stop the configure |
| `sd` | `SUSHIDSP_DISTRIBUTION` | The parts that may be given away |

sushicore knows the two values, who decides, the option, and the word in the tree's name. It knows no
SYCL, no ASIO SDK and no name of a repository. A CLI hands it one `PurposeSwitch`: the variable, and the
libraries below the project whose own `build` takes `--runs-on`. It stands once, in the CLI's
`ModuleProvision`, and `setup`, `package` and `ship` read it there, so none of them can miss it. What a purpose changes next is one more
line in the CMake files of the project it concerns, and no CLI is edited for it.

**A CLI without a switch has no purpose.** `sl`, `sp`, `st` and `sy` build the same thing for everyone,
so they show no `--runs-on` and make no second tree. No code asks which CLI it is in.

Neither purpose changes how code is optimised or how it rounds. A test on this machine checks the
arithmetic that is given away.

### Who decides

| From weak to strong | Said by |
| --- | --- |
| The command | nobody |
| `runs_on` in the settings of the CLI | this checkout |
| `SUSHI_RUNS_ON` | the person or the CI job that starts it |
| `--runs-on this-machine` or `--runs-on any-machine` | one command |

A target written out, as in `SB_SYCL_TARGETS`, wins over the four. The variable of the switch itself is
refused as a `-D`, because it picks the tree.

A library package built inside another build takes the purpose of the build above it. The build above
says so with `--runs-on any-machine` among the library's arguments, and sets `SUSHI_RUNS_ON` to
`this-machine` in its environment, so neither the shell nor the settings of the library's checkout can
make a package its key does not describe.

### `package` and `ship`

Both pack a tree of their purpose. Where the tree is missing, a command that builds nothing stops and
names the one that builds it, and `se ship` is to build it as `se package` does. Both take the Release
tree unless told otherwise.

`sd ship` is sushicore's `register_ship_command`: one command serves both words, and a word adds its
name, its sentence of help and its build type. SushiEngine still says `se package`. `se ship` is to keep
its products, formats, oracles and `verify`. The old spellings get no alias, because an alias would keep
the exception.

### The tree and the key

`any-machine` is a word in the name of the tree, as [TREE_VARIANTS](../TREE_VARIANTS/README.md) asks of
a flag that changes what a tree holds. The two trees never reconfigure each other. The key of a library
package holds the library's arguments, so `--runs-on any-machine` makes another package, and one for this
machine keeps the key it has. It also holds the devices of the choice for `this-machine`. For
`any-machine` it holds none, because the list then lies in the library's sources.

### SYCL targets, the one large change

| Part | Owner |
| --- | --- |
| The devices of this machine | `DEVICE_SELECTION` |
| The cards a project is tuned for | The project, as SushiBLAS's presets are today |
| The portable targets, how a device is spelled, whether it can be compiled for | The toolchain and its file in `sycl_toolchains` |

| Toolchain | NVIDIA | AMD | Intel |
| --- | --- | --- | --- |
| SushiSYCL | One image per tuned card, and PTX of `sm_75` for the rest | One per tuned card, and one per Radeon family from `gfx10-1` on | One SPIR-V module |
| intel-llvm, oneAPI | One image, for the oldest card of the list | One for every Radeon from `gfx1010` to `gfx1201` the compiler names | One SPIR-V module, and native code for each card in the list |

DPC++'s adapter loads the first NVIDIA image of a program whatever the card is, so a second one is never
safe and a newer card runs no kernel tuned for it. With code for `sm_75` alone, a GeForce RTX 30 or 40
multiplies matrices of halves with another kernel than in a build for that machine. The result is right,
but a hardware report from such a kit does not show the kernel a normal build runs, and the page of the
option says so. AdaptiveCpp has one generic image, which it finishes on the user's machine; no build of
ours has used it for this yet.

**One answer per toolchain.** `sushi_sycl_portable_devices()` takes the cards a project is tuned for and
gives the devices that reach every other GPU. The project compiles for both lists. With `sm_75` among the
tuned cards SushiSYCL adds no NVIDIA entry, because the PTX in that card's entry serves the rest. A card
the toolchain has no support for is left out with one line, as SushiSYCL does with AMD's Instinct. A
missing toolkit stops the configure.

**A project names a card only where its kernels differ on it,** since each entry compiles every device
source once more. SushiBLAS's kernels test for `sm_75`, for `sm_80`, for the matrix instructions of two
Radeon generations and for one dot product, and for no single card. Its list for SushiSYCL can then fall
from 24 device passes to 8: `sm_75`, `sm_80`, `gfx1012`, the four Radeon families and SPIR-V. A GeForce
runs finished code of a lower card with the same major number. Whether code scheduled for `sm_80` is as
fast on an `sm_86` card is measured on the RTX 3080 Ti first, and the list stays whole until then.

**The host chooses a kernel only where every code the card may run holds it.** A library picks a kernel by
the card it finds, and the code of a family lacks what its oldest card lacks: `gfx1011` adds products of
halves in one instruction, and `gfx10-1-generic` cannot, because `gfx1010` is in that family. A kernel
compiled empty there would return without writing its result. So the code of a family holds a body for
each kernel the host may choose on one of its cards, with plain arithmetic in place of the instruction.

The devices reach the compile lines as names of architectures, settled once at the configure. A line that
said `this-machine` would let a compiler cache hand the code of one card to another.

An `any-machine` build needs the toolkits of makers whose cards the builder does not have, so
`setup --runs-on any-machine` installs those too. Each GPU backend names one architecture whose toolkit
serves the whole list, so the setup asks for that one beside the GPUs of the machine. A CI job that
releases compiled kernels has to take the option. No repository has such a job yet.

### Set aside

- **`--fast`.** In other compilers it relaxes arithmetic, and it says nothing about where a program runs.
- **`native`.** It is SushiEngine's thread-pool backend.
- **The build type as the answer.** Release is also what a person measures with on one card.
- **A list of the CLIs without SYCL.** It would have to be edited for each new repository, and it would
  still be wrong for SushiDSP, which has a purpose and no SYCL.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | The purpose in sushicore: the two values, the order that overrides them, the switch of a project, the word in the tree's name, the arguments of a library package, and the Release tree for `package`. Done when its tests give the value for every command at every step of the order, and a CLI without a switch shows no option | verified |
| 2 | The verb `ship` beside sushicore's canonical verbs, as `toolchain` is, and `se ship` and `sd ship` in place of `package`, with SushiEngine's editor, both release workflows and every page. Done when no source of either repository names the old spelling and a game built from the editor ships. Missing: `se ship` | building |
| 3 | SushiDSP's switch. Done when `sd ship` archives `build/<compiler>-release-any-machine` and the plain Release tree is never reconfigured for it. Missing: an archive made by hand; the tests stand in for the build | built |
| 4 | The switch in sr, sb, sa and se, with the SYCL targets it changes, and setup for it; it needs the device list of DEVICE_SELECTION. Done when a plain sb build names the GeForce of the test machine alone in its compile lines, and one with `--runs-on any-machine` names the whole list, SushiRuntime's package included. Missing: `se`, the purpose of `report kit`, which asks for none, and every configure and build with the option | building |

## Open questions

None.
