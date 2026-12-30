# Command surface

**Describes:** `source/sushicore/provision/commands.py`, `source/sushicore/provision/package_command.py`, `source/sushicore/provision/packing_command.py`, `source/sushicore/provision/ship_command.py`, `source/sushicore/diag_commands.py`, `source/sushicore/root_options.py`, `source/sushicore/command_groups.py`, `source/sushicore/testing/commands.py`, `source/sushicore/testing/session.py`, `source/sushicore/clean_command.py`, `source/sushicore/run_options.py`, `source/sushicore/command_surface/build_command.py`, `source/sushicore/command_surface/devices_command.py`, `source/sushicore/device_chooser.py`, `source/sushicore/command_surface/run_command.py`, `source/sushicore/command_surface/bench_command.py`, `source/sushicore/command_surface/check_command.py`

The commands below are the ones this package declares for a CLI. A module's own commands, such
as `sa train`, are declared by the module and are not listed here. `--describe` prints the surface of a
CLI, its own commands included and its hidden ones left out, as one JSON document.

## Exit codes

| Code | Means |
| --- | --- |
| `0` | The command did what it was asked to do |
| `1` | The command ran and failed: a step failed, a check found a fault, a file could not be written |
| `2` | The command could not act on the request: an unknown group, an unknown toolchain, no workspace, a path that is not a workspace, a missing module |
| `127` | `package` or `ship` found no cmake or CPack |

`setup`, `link`, `unlink` and `doctor` end with one `result` event in machine mode, whatever their code, except
`doctor` with a `--for` group it does not know, which exits `2` without one. `package` and `ship`
emit none; their exit code is the installer's.

## Before any command

| Option | Does |
| --- | --- |
| `--version` | Prints the version of the CLI and exits `0` |
| `--describe` | Prints the catalogue of commands, options and groups as JSON and exits `0` |

## Provisioning

`setup`, `doctor`, `link` and `unlink` are declared once by `register_provision_commands`, and `package` and
`ship` by `register_package_command` and `register_ship_command`. A binary install carries `doctor` alone.

| Command | Options | Does |
| --- | --- | --- |
| `setup` | `--dry-run`, `--yes` or `-y`, `--toolchain` (repeatable), `--accept-licences` | Provisions what the module needs to build. For each maker that has a [device](#the-devices) at `build` or above that is its toolkit, or the tools the chosen toolchain brings in its place. Where that toolchain needs an OpenCL driver, the processor has none and the module pins it, that is Intel's as well; then runs `doctor` |
| `doctor` | `--for GROUP` | Reports the checks of the module; `GROUP` is `build`, `test`, `infer`, `eval` or a group the module adds, and every check of the group is required. Exits `1` when a required check fails |
| `link` | `--workspace PATH` | Records the module in a workspace, which must carry its marker, as one operation |
| `unlink` | `--workspace PATH` | Removes the module's entry and its link |
| `package` | `--build-dir`, `--prefix`, `--no-archive`, `--force` | Installs a built library to a prefix and archives it with CPack; the tree is the plain Release one, `build/<compiler>-release`, unless `--build-dir` names one |
| `ship` | `--build-dir`, `--prefix`, `--no-archive`, `--force` | Does the same with the programs of a repository |

Where a CLI builds something else [for any machine](../guides/CLI_INTEGRATION.md#what-a-build-is-made-for),
both also take `--runs-on this-machine` or `--runs-on any-machine`, and their tree is
`build/any-machine-release` unless told otherwise. `setup` of such a CLI takes the
option too: with `any-machine` it also installs the toolkits of the makers no GPU here comes from.

## The SYCL toolchain

`toolchain` is declared once by `register_toolchain_command`, for a CLI whose module compiles SYCL.

| Command | Argument | Does |
| --- | --- | --- |
| `toolchain` | none | Lists the toolchains, marks the chosen one and names what installs each missing one |
| `toolchain NAME` | `intel-llvm`, `adaptivecpp`, `oneapi` or `sushisycl` | Writes the choice to `cli/config.local.toml`; every later build of this module, and of the libraries it builds, uses it. An unknown name exits `1` and lists the known ones |

An environment variable such as `SB_SYCL_TOOLCHAIN` and the setting `cxx` outrank the file. The command says so when one of
them does.

## The devices

`devices` is declared once by `register_devices_command`, for a CLI that builds, runs or installs for the
devices of a machine. `machine_device_chooser` gives the service behind it; `settings=` hands it the
program's configuration, whose toolchain decides what a GPU needs.

| Command | Does |
| --- | --- |
| `devices` | Lists the GPUs and the processor with their kind, architecture, memory and level, and who set the level |
| `devices NAME` | Lists the devices the name fits |
| `devices NAME LEVEL` | Sets `off`, `build`, `use` or `share` for every device the name fits |
| `devices NAME main` | Makes the one device the name fits the main one, and turns it on when it is off |
| `devices NAME auto`, `devices auto` | Forgets the choice for the devices the name fits, or every choice |
| `devices --choose` | Sets every device in one view: arrows for the device and the level, `m` for the main one, `a` for automatic, enter to save, escape to leave. It exits `1` where the input or the output is no terminal |

A name is a maker (`nvidia`, `amd`, `intel`), `integrated`, `cpu`, an architecture such as `gfx1200`, an
address on the bus, the start of an id, or a part of the device's name. An architecture no device here
has takes the level `build` alone. An unknown name or level exits `1` and lists the known ones.

The choice is the file `devices.txt` in `~/.sushisystems`, one for every Sushi program of the user;
[the package](../../source/sushicore/devices/README.md) holds its format, the levels and the automatic
rule. `SUSHI_DEVICES` outranks it, and the command says so.

Setup and the build read the levels. A running program does not: it uses every device it holds
kernels for, so `main`, `use` and `share` are kept and change nothing there yet.

A list or a change names each toolkit that kernels need and this machine lacks, also where one is here
that does not serve the GPUs, with the command that installs it: `setup`, or the word
`machine_device_chooser` was given as `setup=`. A program that installs none gives an empty word, and the
line then names no command. A change that leaves a maker without a device at `build` names the folder of
its toolkit, and its size where a setup installed it. The command installs and deletes nothing.

## Tests

`test` is declared once by `register_test_command`, for a CLI whose tests run under CTest.

| Command | Options | Does |
| --- | --- | --- |
| `test` | `--label` or `-l` (repeatable), `--filter` or `-f`, `--repeat` or `-r`, `--jobs` or `-j` (used exactly as given; when absent, the `build_jobs` key of `[tool]` in the config, else the hardware threads less four, at least one, as a ceiling that the run lowers to fit the free memory at 256 MB per `small` test or 1024 MB per `medium` or `large` one, and prints the count), `--all`, `--shuffle/--no-shuffle`, `--seed N`, `--sanitize NAME`, `--cli` | Runs the tests of the build tree, `small` and `medium` unless a label is named, with CTest writing a JUnit file, in a shuffled order whose seed it prints, then prints the budget line |

`--label quarantined` alone runs the quarantined tests and no size. `--label large` without `--filter` exits
`2` before anything runs; `--all` adds every size and lifts that rule. A tree that is absent, or that the
module reports as faulty, also exits `2`.

On Windows `CMakeDriver.ctest_run` starts each program of the shards once, listing no test, before CTest. A missing library
of one, or one of another version, ends the command with exit code `1` and one line that names the program and
the reason. CTest would start the program once a shard, and Windows shows a window for each start that fails.

`--sanitize` builds the tree of that sanitizer and tests it; the run is not judged by the time limits and prints no budget line, because a sanitizer slows every test several times and its oracle is its report. A CLI that builds a sanitizer tree of its own, such as `sr test --type asan`, passes `time_limits=False` to `run_tests` for the same reason. `--cli` runs the pytest suite of the CLI itself for the
labels and nothing else: it starts no CTest, writes no JUnit file, prints no budget line and checks neither the
large rule nor the tree, and it exits `2` when given `--filter`, `--repeat`, `--jobs`, `--all` or `--sanitize`. A CLI
shows an option only when it has what the option needs. Using a hidden one exits `2`, and a sanitizer the CLI does
not build exits `2` and names the ones it does, or `none`.

The shuffle is on unless `--no-shuffle` is given. The seed is `--seed`, or a random one from 1 to 99999 that the
command prints; it reaches the GoogleTest programs as `GTEST_SHUFFLE` and `GTEST_RANDOM_SEED`, which CTest passes on
to each test. `--cli` does not shuffle. A module whose CTest call neither names `shuffle_seed` nor takes `**keywords` runs in the
given order, and the command warns.

A build can register the cases of a program in shards, CTest tests named `<program>.<size>_shard_<i>of<N>`, or `<program>.<size>_quarantined`, that each
write GoogleTest XML to `test_results/gtest/<name>.xml` in the tree. The command empties that folder before a run, and
the budget reader gets it as `--cases` when the run left files there. Over such a build `--filter` is a GoogleTest
filter, and CTest cannot narrow a shard that names its own `--gtest_filter`, which GoogleTest ranks above the
variable. A module that hands the command a `run_program` has the command run the selected shards itself: it reads each
shard's program, size filter, `GTEST_TOTAL_SHARDS` and `GTEST_SHARD_INDEX`, labels and timeout from the tree's
`CTestTestfile.cmake` files and runs the program with `--gtest_filter` set to the cases the shard's filter and `--filter`
both select (the shard's negative patterns and the filter's are kept; a shard that can hold no such case is not run, going by its
filter and by the suites an unfiltered run of the present build listed for its program and size; a filter with a
pattern that reaches no suite the listing names starts every selected shard),
the shard's variables and timeout, `--jobs` shards at once, and `--gtest_output=xml:` into `test_results/gtest/<name>.xml`.
A filter over 16000 characters goes into `<name>.flags` beside it, and the program gets `--gtest_flagfile`.
The exit codes of the shards go into the JUnit file, so the rerun and the budget line work as for a CTest run, unless a program cannot load a library, which ends the command. An
unfiltered run stays on CTest. A module with no `run_program` gets the filter as `GTEST_FILTER`, which a shard that names
its own filter overrides, and one whose CTest call neither names `gtest_filter` nor takes `**keywords` keeps the `-R`
pattern, and the command warns.

A failed CTest test is rerun once, alone, after the run and before the budget line; a pass on the rerun is reported
flaky, and the exit code stays CTest's. A failed shard reruns only its failing cases, read from its XML, by
`--gtest_filter` on its program, through the `run_program` the module hands the command, into `test_results/rerun`,
which the reader gets as `--rerun`. Any other failed test, and a shard whose cases cannot be read or whose module has no
`run_program`, reruns whole by `ctest -R` into a JUnit file of its own. In a filtered run a shard whose cases
cannot be read runs again under the same filter.

The budget line comes from the budget reader of the package, `python -m sushicore.tools.testing.test_budget`, which
holds the budgets of the `testing` skill; a repository carries no copy of it. The JUnit file is `junit.xml` in the tree's `Testing` folder; a run that wrote none prints
a warning instead. The reader first lists the tests over a limit, which run again alone, one at a time: the cases of a
shard into `test_results/slow`, any other test into
`slow_junit.xml` in the tree's `Testing` folder. It then judges each by its time alone. When CTest passed, a broken limit ends the run with exit
code 1, and a reader that cannot judge the run, such as one given a results file it cannot parse, with 2; when CTest failed, the code
stays CTest's. A run of a tree the module does not report as current ends its line with
"(not rebuilt)" and never gates; the repository's budget exemption file, `budget_exemptions.toml` in its tests folder
when present, is handed to the reader. An entry there is `"Suite.Case" = "B-12"`, or
`{ id = "B-12", platforms = ["linux"] }` to hold only on the platforms named (`linux`, `windows`, `macos`).

CTest gets `resources.json` in the tree's `Testing` folder as its resource file: one `gpus` slot, the accelerator the
machines that run the tests carry, so the shards that declare `RESOURCE_GROUPS gpus:1` run one at a time. A filtered run
over shards runs the shards that need an accelerator one after another for the same reason, and the others `--jobs` at
once.

## Cleaning and running

`clean` is declared once by `register_clean_command`, and the options of a `run` command by `run_options`.

| Command | Options | Does |
| --- | --- | --- |
| `clean` | `--type` or `-t` (repeatable), `--sanitize` (repeatable), `--toolchain NAME` where a CLI builds with several SYCL toolchains, `--all`, the extra flag a CLI names, one flag per tree feature a CLI declares (such as `--distributed`), `--yes` or `-y` | Lists the build trees the selection holds and removes them only with `--yes`; without it nothing is removed, and the exit code is `2` when there was a tree to remove. `--all` selects the whole build folder and takes no `--type`, `--sanitize`, `--toolchain` or feature flag |
| `run` | `--type` or `-t`, `--pick`, `--all` | `--type` runs from the tree of that type. `--pick` offers the built examples to choose from, and `--all` with it also lists the test and benchmark programs. `--sort`, the old spelling of `--pick`, is hidden and names its replacement |

## Building, running, benchmarks and checks

`build`, `run`, `bench` and `check` are declared by `register_build_command`, `register_run_command`,
`register_bench_command` and `register_check_command` in `command_surface`. Their flags, and the verbs
and panels every CLI shares, are in [Command line interface](../guides/COMMAND_LINE_INTERFACE.md). A
value the shared flags refuse, such as a build type the CLI does not build or `--sanitize
address,thread`, exits `2` before the CLI's service runs; otherwise the exit code is the service's.

## Diagnostics

| Command | Options | Does |
| --- | --- | --- |
| `config` | none | Prints every resolved setting and the file it came from |
| `env` | `--all` or `-a` | Prints the environment build processes run under, the build-relevant part unless `--all` |

## Groups

`backlog`, `design` and `map` are named once in `command_groups`, and a test checks a CLI carries
them with `missing_groups`. `register_records_commands` adds all three. Its `registrars` argument
is the sequence of functions that add them, so a caller passes its own in one group's place.
`docs bundle` is declared by `docs_bundle/commands.py`.

| Group or command | Does | Reference |
| --- | --- | --- |
| `backlog` | Reads and changes the backlog; `check` exits `1` on a finding | [Backlog](BACKLOG.md) |
| `design` | Reads and changes the design topics; `check` exits `1` on a finding | [Design topics](DESIGN.md) |
| `map` | Shows who depends on whom in a repository and what is wrong with it, in a window or as a terminal answer; `problems --check` exits `1` on a violation the repository has not accepted | [Map](../../source/sushicore/map/README.md) |
| `check` | Runs every shared checker on a repository; `python -m sushicore.tools` runs them, and its `install-hooks` points git at the hooks | [Shared tools](../../source/sushicore/tools/README.md) |
| `report` | Measures a machine's devices with the project's benchmarks and reads the reports of many machines; `create_report_app` without a source only reads them | [Hardware report](../../source/sushicore/hardware_report/README.md) |
| `docs bundle` | Bundles the published documentation for a release | [Documentation bundle](DOCS_BUNDLE.md) |
