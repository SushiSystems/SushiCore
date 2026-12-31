# CLI integration

**Describes:** `source/sushicore/aliases.py`, `source/sushicore/cli_console.py`, `source/sushicore/command_surface`, `source/sushicore/diag_commands.py`, `source/sushicore/entry.py`, `source/sushicore/errors.py`, `source/sushicore/job_resolution.py`, `source/sushicore/provision/commands.py`, `source/sushicore/provision/package_command.py`, `source/sushicore/root_options.py`, `source/sushicore/testing`, `source/sushicore/typer_help.py`

How a Sushi CLI takes its console, its help screen and its shared commands from SushiCore. The
CLI is a Typer application; install SushiCore with the `typer` extra.

## The console

Build the console on first use, not at import. Finding the CLI's `cli/` directory walks up for a
root marker and fails outside a checkout, so a console built at import breaks `--help` there.
`LazyConsole` takes the resolver and calls it the first time something prints:

```python
# <package>/console.py
from sushicore.cli_console import LazyConsole

from .config import config_dir  # the CLI's own resolver for its cli/ directory

lazy = LazyConsole(config_dir)


def __getattr__(name: str):
    return lazy.attribute(name)
```

Source: not compiled

Other modules of the CLI then write `from . import console` and call `console.info(...)`,
`console.error(...)`, `console.table(...)` and the rest of the facade. `lazy.get()` returns the
`Console` object itself. Outside a checkout the console is built from the `extra_sources` the CLI
passed to `LazyConsole`, none by default, and uses the defaults for the rest.

`LazyConsole` hands the console the files `config.toml` and `config.local.toml` from that
directory. `build_console` reads only their `[cli]` table, so the same files can hold the
`[tool]` build configuration. [Configuration](../reference/CONFIGURATION.md) lists the keys.

Set `lazy.machine = True` while parsing the command line to get the JSON event stream; see
[JSON events](../reference/JSON_EVENTS.md).

## The help screen

```python
import typer
from sushicore.typer_help import help_group

from . import console

app = typer.Typer(cls=help_group(console.lazy.get), rich_markup_mode="rich")
```

Source: not compiled

Pass the same class to every `add_typer` sub-application. What the page shows and when the logo
appears is in [`sushicore/help/README.md`](../../source/sushicore/help/README.md).

## The shared surfaces

Every Sushi CLI registers the same surfaces, each with one call.

| Call | Gives the CLI |
| --- | --- |
| `sushicore.root_options.register_root_options(app, distribution=...)` | `--version` and `--describe`, the command catalogue as JSON |
| `sushicore.diag_commands.register_diagnostic_commands(app, diagnostics, program=..., panel=...)` | `config` and `env` |
| `sushicore.provision.commands.register_provision_commands(app, module)` | `setup`, `doctor`, `link`, `unlink` |
| `sushicore.provision.package_command.register_package_command(app, module)` | `package`, which installs a built library to a prefix for the projects that link it; every library CLI registers it |
| `sushicore.provision.ship_command.register_ship_command(app, module)` | `ship`, which installs built programs to a prefix for the people who run them; a CLI whose repository makes such programs registers it |
| `sushicore.testing.register_test_command(app, module)` | `test`, which runs the CTest tests by size label with the timeout of the sizes it selects (1 s, 10 s, 120 s), writes a JUnit file and, unless the run is a sanitizer's, prints the budget line; every CLI with CTest tests registers it |
| `sushicore.command_surface.register_build_command(app, service, *, program, build_types, ...)` | `build` with `--type`, `--sanitize`, `--define`, `--jobs`, `--keep-going`, `--no-test` and `--report` |
| `sushicore.command_surface.register_run_command(app, service, *, program, build_types, ...)` | `run` with `TARGET`, `--type`, `--pick`, `--all`, `--no-build` and the arguments after `--` |
| `sushicore.command_surface.register_bench_command(app, service, *, program, build_types, ...)` | `bench` with `--type` |
| `sushicore.command_surface.register_check_command(app, service, *, program, ...)` | `check` with `--report` and `--rule` |
| `sushicore.command_surface.register_records_commands(app, *, program, project_root, ...)` | `backlog`, `design` and `map`, listed under Records; `registrars` is the sequence of functions that add them, so a caller passes its own in one group's place |
| `sushicore.aliases.AliasTable(program, aliases, *, stream=None, environ=None)` | Old spellings that still run, hidden, and name their replacement; the notice goes to `stream`, the standard error stream when None |
| `sushicore.entry.run(app, report)` | An entry point that turns a `SushiCoreError` into one line and exit code 1 |

A CLI whose `test` must also build first, or take options of its own such as `--type`, `--clean` or
`--package`, keeps its own command. It takes the shared options from `sushicore.testing` (`label_option`,
`filter_option`, `repeat_option`, `jobs_option`, `all_option`, `shuffle_option` and `seed_option`), so they are spelled alike in every CLI, builds
what it needs, and ends with `run_tests(module, selection, ...)`, which refuses an unfiltered `large` run, writes
the JUnit file and, unless the run is a sanitizer's, prints the budget line. Only the shared
options are guaranteed identical across CLIs.

A CLI whose repository registers its test cases in shards also gives `ModuleTests` a `run_program(program, arguments)`, which runs the
named test program with the CLI's runtime environment, and a CTest call that takes `gtest_filter`; `CMakeDriver.ctest_run` does.
The first is `sushicore.testing.program_runner.ProgramRunner(build_dir, tools.runner.run, env)`: it finds the program's executable in the tree's shard registrations.
Without the first, a failed shard reruns whole, and `test -f` reaches the shards only as `GTEST_FILTER`, which a shard's own
`--gtest_filter` overrides. With it, `test -f` runs the selected shards through `run_program`, which takes the keywords `env` and `timeout`; `ProgramRunner` does.

`register_root_options` installs the application's callback, so the application must not have
one of its own. A CLI that needs a root option of its own builds its callback from
`version_option` and `describe_option` in the same module.

`register_diagnostic_commands` takes `env=False` from a CLI whose `env` command has flags of its
own and is declared there.

`AliasTable.flag_announcer(old)` gives the callback of a hidden old flag, so a renamed flag is one
hidden option that ORs with the new one. `AliasTable` prints one notice per process, to a terminal only. Setting
`<PROGRAM>_NO_DEPRECATION_NOTICE=1` silences it, for example `SR_NO_DEPRECATION_NOTICE=1`.

`package` and `ship` are one command under two words (`packing_command.py`). Both take `--build-dir`
(default `build/default-release`), `--prefix` (default `build/dist`), `--no-archive` and `--force`. The command runs `cmake --install` of the tree into the prefix and CPack unless
`--no-archive` is given. The install prints its command and one line counting the files it
copied and the ones already up to date; cmake's own lines appear only when the install fails.
It stops when the tree is not configured, and clears a prefix it did not stage only with
`--force`.

A CLI whose project links Sushi libraries consumes them as built packages. Before the configure
it calls `cfg.sushi_packages(root, build_type, options)`, which returns a `PackageSet`. The CLI
prints `package_set.lines()`, appends `cfg.sushi_definitions(root, package_set)` and
`package_set.definitions()` to the configure arguments, and prepends
`package_set.run_dirs(cfg.platform)` to `PATH` or `LD_LIBRARY_PATH` with
`build_env.prepend_path`. `sushi_packages.configure_arguments` builds that argument list, and
`sushi_packages.RunDirs.for_module(<module>)` keeps the run-time folders in the build tree, so `test` and `run`
prepend them without resolving again. The flags name the consumer's own copy of each package,
whose unchanged files keep their times, so a new digest compiles again only what changed and the
CLI cleans nothing. `options` maps a library name to the extra `build` arguments that
library takes; `libraries=["sushilog"]` resolves only the named libraries and what they depend on, and
`sushi_definitions` then adds no `-D<NAME>_DIR` for a library left out.

A CLI whose trees differ by sanitizer, distributed layer or purpose declares one
`sushi_packages.PackageRules` and asks it for the build type, the `options` and the `gpus` of a tree:

```python
rules = PackageRules(PurposeSwitch("SB_ANY_MACHINE", ("sushiruntime",)),
                     distributed=("sushiruntime",),
                     thread_by_flag=("sushilog", "sushiprofiler"),
                     thread_by_type=("sushiruntime",))
```

Source: not compiled

The tree type of the CLI needs the properties of `IConsumerTree` and nothing else. An option only one
project has, such as a list of device targets, the CLI adds to what `options(tree)` returns.

A CLI that is also a
library takes `--build-dir <path>` and `--lean` on `build`, which sushicore passes when it
builds the library's package. `ModuleConfig.load` puts the compiler and the toolchain of the build
above into its settings.

## What a build is made for

A CLI whose project builds something else for a machine nobody has seen than for the one it runs on
declares one `PurposeSwitch` of `sushicore.build_purpose`: the CMake variable its project reads, ON for
any machine, and the Sushi libraries below it whose own `build` takes `--runs-on`. A CLI that builds the
same for everyone declares none and gets no option.

- The settings class declares `runs_on: str = ""`, and the profile names the variable that outranks it:
  `extra_env_overrides={K_RUNS_ON_FIELD: K_RUNS_ON_VARIABLE}`.
- `runs_on_option("build")` is the default of the `--runs-on` parameter, an `Optional[Purpose]`, of each
  command that builds or finds a tree.
- `choose_purpose("build", cfg.runs_on, asked)` is what the command builds for: the option, else
  `SUSHI_RUNS_ON`, else the `runs_on` config key, else what the command itself is for. `package`, `ship`
  and `report kit` are for any machine, every other command for this one.
- `switch.feature` goes into the `TreeVariants` of the CLI and `switch.words(purpose)` among the enabled
  words, which gives the tree `build/<compiler>-<type>-any-machine`, its define and its refusals.
- `PackageRules(switch, ...)` merges `switch.library_options(purpose)` into the `options` of `sushi_packages`.
- `ModuleProvision(purpose_switch=switch)` gives `setup`, `package` and `ship` the option, and makes the
  last two pack the tree of their purpose. `compiler=` of `register_package_command` and
  `register_ship_command` returns the first word of that tree's name from the settings.

## The SYCL toolchain

A CLI whose module compiles SYCL derives its settings from `StackConfig` and takes five things from
sushicore, so it names no toolchain itself:

- `register_toolchain_command(app, ToolchainChooser(...), program=..., names=...)` adds
  `<cli> toolchain`.
- `cfg.toolchain` is the compiler of the tree's `TreeName`, and
  `toolchain_tree.refuse_another_toolchain(build_dir, cfg.toolchain)` stops a configure of a tree that
  another toolchain built.
- `toolchain_tree.toolchain_definition(cfg.toolchain)` is the configure argument the CMake modules
  read; `cfg.sycl_toolchain().definitions(cfg.toolchain_search(root))` are those the toolchain adds.
- `StackBuildEnv` is the environment of the build.
- `clean_command.ToolchainTrees`, handed to `register_clean_command` as `toolchains`, gives `clean` the
  trees of every toolchain and the flag `--toolchain <name>`. `--type debug` alone selects the tree
  `build --type debug` uses with the chosen toolchain.

The provisioning commands and the `ModuleProvision` value they are registered from are in
[`sushicore/provision/README.md`](../../source/sushicore/provision/README.md).

## The entry point

The console script names a `main` function that hands the application to `entry.run`:

```python
from sushicore import entry

from . import console
from .cli import app


def main() -> None:
    entry.run(app, lambda message: console.error(message))
```

Source: not compiled

The reporter looks the printer up when it is called. Passing `console.error` directly reads the
attribute before `run` starts, and a console built from a malformed config file fails on that
read. When the reporter itself raises a `SushiCoreError`, `run` prints the line to stderr.

A failure the user can act on derives from `sushicore.errors.SushiCoreError`. Anything else
stays a traceback.

## Building and running

[Command line interface](COMMAND_LINE_INTERFACE.md) is the surface these commands give. Each of
`build`, `run`, `bench` and `check` is one call in `sushicore.command_surface`, and the CLI hands it
a service: an object with one method, `build`, `run`, `bench` or `check`, that takes the command's
request and returns the exit code. The command parses the flags, refuses a bad value with exit code
`2` before the service runs, and builds the request:

| Command | Service method | Request |
| --- | --- | --- |
| `build` | `BuildService.build` | `BuildRequest`: `build_type`, `sanitizers`, `defines`, `jobs`, `tests`, `report`, `keep_going` |
| `run` | `RunService.run` | `RunRequest`: `build_type`, `target`, `pick`, `list_all`, `build`, `arguments` |
| `bench` | `BenchService.bench` | `BenchRequest`: `build_type` |
| `check` | `CheckService.check` | `CheckRequest`: `report`, `rule` |

Every request also carries `extra`, the values of the CLI's own options by name, and `obj`, the
`ctx.obj` the CLI's root callback set, such as its workspace.

```python
from sushicore.command_surface import (BuildRequest, BuildTypes, CommandParameter,
                                       register_build_command)


class _Build:
    def build(self, request: BuildRequest) -> int:
        return project_svc.build(request.build_type, request.sanitizers, request.defines,
                                 jobs=request.jobs, tests=request.tests,
                                 edges=request.extra["edges"], report=request.report, workspace=request.obj)


register_build_command(
    app, _Build(), program="sd", build_types=BuildTypes(("debug", "release", "relwithdebinfo"), "debug"),
    parameters=[CommandParameter("edges", bool, typer.Option(False, "--edges", help="..."))],
    examples=["sd build --edges  # Print the build's edges by kind"])
```

Source: not compiled

- `build_types` is a `BuildTypes(names, default)`; `bench` takes its own, whose default is the type
  a timing is taken on. `--type` arrives as the name, a `str`.
- `--sanitize` arrives as `sanitizers`, each kind once in the order `address`, `undefined`,
  `thread`, so `",".join(request.sanitizers)` is the `<PREFIX>_SANITIZE` value `sushi_sanitizers`
  reads and two spellings of one set name one tree. `sanitizers=` narrows the kinds a CLI builds.
- `parameters` adds options of the CLI's own after the shared ones. A `CommandParameter(name,
  annotation, default)` is one function parameter as Typer reads it; a name the command already
  declares is refused with `ParameterNameError`.
- `register_run_command` takes `aliases=` and `old_pick=` for a renamed `--pick`: with the table,
  the hidden flags `old_pick` names (`--sort` by default) also mean `--pick`, and the table holds
  the row `<program> run <first flag>`.
- `panel` defaults to the canonical panel of the verb. A CLI with commands of its own puts them in
  one domain panel; `CommandPanels(domain).order()` is the order to register in.
- `examples` adds lines to the help page after the shared ones.
- `configured_jobs` is a function that reads the `build_jobs` key of the CLI's config when the command runs, such as
  `lambda: load_config().build_jobs`. `register_build_command` hands the service
  `resolve_jobs(--jobs, build_jobs)`: the flag, else the key when it is above 0, else `default_jobs()`,
  the hardware threads less four and at least one. A CLI with a `build` of its own calls
  `sushicore.job_resolution.resolve_jobs` the same way, with `hardware_threads` as its third argument
  when the memory gate admits the compile jobs. A CLI with a `test` of its own hands `run_tests` the
  bare `--jobs` value. `run_tests` uses it exactly, and without one it starts from
  `ModuleTests.configured_jobs`, else `default_jobs()`, and `choose_jobs` lowers that to fit free memory.

A CLI that keeps its own `build`, `run`, `bench` or `check`, because it has not moved yet or the
command takes a shape the shared one has not, declares the shared options from
`sushicore.command_surface` (`type_option`, `sanitize_option`, `define_option`, `jobs_option`,
`keep_going_option`, `no_test_option`, `target_argument`, `no_build_option`, `report_option`,
`rule_option`), each a `CommandParameter` whose `annotation` and `default` it writes into its function. `parse_sanitizers`
reads a `--sanitize` value the same way the shared command does. `report_option(help)` takes the help line of
the command that declares it; `build` says what its report holds, and `check` keeps the default.

`clean` is `clean_command.register_clean_command`, which lists the trees a `--type` or `--sanitize`
filter selects and removes them only with `--yes`; a CLI gives it a `TreeCatalog` of the trees it makes.

`TreeName(compiler, build_type, sanitizer, features).directory(root)` of `sushicore.tree_name` is the tree of
a build, `build/<compiler>-<type>` with the words of its flags behind it. The compiler is `cfg.toolchain` where the module
compiles SYCL, and otherwise `compiler_name(cfg.resolved_compiler(root))`. Pass `generator=`
where a build may use Visual Studio, which compiles with MSVC whatever compiler is found.

A flag that changes what a tree contains, such as `--distributed`, gives the tree a name of its
own: `build/sushisycl-release-distributed`, or `build/sushisycl-debug-asan-distributed` beside a sanitizer. A CLI
declares each as a `TreeFeature`, a word, the CMake variable it sets and, where a person types
something else than the word, the flag, in one `TreeVariants` of
`sushicore.tree_variants`. That object answers the words of a tree's name in their order, the `ON` or `OFF` define of
every feature, and two refusals: a `-D` that sets a feature variable and a tree whose cache
disagrees with its name. As the `variants` of the catalog it gives `clean` one
selecting flag per feature. A command without the flag works in the plain tree with the feature
off; a cached value is never inherited.

A CLI calls `refuse_defines` when it reads its flags. Before a configure it calls
`sushicore.tree_guard.refuse_unfit_tree`, which refuses another build type, a cache that disagrees
with the tree's name (`VariantClaim`), a stopped memory gate and a tree CMake cannot configure
again. Its `source` argument is the folder that configure passes to `-S`.

SushiCore supplies what the services call: `proc.Runner` to spawn a child,
`cmake_driver.CMakeDriver` for the cmake and ctest command lines, `build_env` and `compiler_build_env` for the environment
they run under and `discovery.ExecutableIndex` to list what a build produced. A run service starts
its program through `run_program.run_program`, so every CLI offers the built examples, each
described, and `--all` lists every program. A CLI's own `run` command declares `pick_option()` and
`list_all_option()` from `run_options`, and `old_pick_option(table, old)` for a renamed flag.

A CLI's test asserts its surface with `assert_registers_verbs(app, excluded=[...])`, which fails
naming each canonical verb the application lacks, `excluded` aside, and refuses to exclude a verb
that is not canonical.

## Testing a CLI

Each port a CLI's code calls has an adapter that ships beside it and holds everything in memory,
so a CLI test imports it instead of writing a stand-in:

| Port | Adapter |
| --- | --- |
| `proc.CommandRunner` | `proc_memory.RecordingRunner` records each command's argv, folder and environment in order and answers the exit codes, output lines and error output scripted in advance; a `capture` returns the lines as its stdout and prints nothing, and records its `timeout`; `script_timeout()` makes the next capture answer `proc.K_TIMEOUT_EXIT_CODE` (124) as `Runner.capture` does when a command outlives its `timeout` |
| The console (`proc.ConsoleLike`, `testing.module_tests.TestConsole`) | `console_memory.RecordingConsole` records every call as a kind and its arguments, `.texts(kind)` lists the text of one kind |
| `diag.ConfigModule` | `diag_memory.InMemoryConfigModule` |
| `provision.git_client.IGitClient` | `provision.git_client_memory.InMemoryGitClient` |
| `provision.fragments.IDependencySource` | `provision.fragments_memory.InMemoryDependencySource` |
| `provision.gpu.backend.ToolkitLocator` | `provision.gpu.backend_memory.InMemoryToolkitLocator` |
| `provision.gpu.adapter_builder`'s build step executor and builder | `provision.gpu.adapter_builder_memory.InMemoryBuildStepExecutor` and `InMemoryAdapterBuilder` |
| `provision.gpu.toolkit_vendor.ToolkitVendor` and the GPU hardware probe | `provision.gpu.toolkit_vendor_memory.InMemoryToolkitVendor` and `FixedHardware` |
| The CUDA architecture probe of `provision.gpu.cuda_selection` | `provision.gpu.cuda_selection_memory.TableArchitectureProbe` |
| The CUDA redist index and installer | `provision.gpu.cuda_vendor_memory.InMemoryRedistIndex` and `InMemoryRedistInstaller` |
| `provision.gpu.toolchain_part.ToolchainPart` | `provision.gpu.toolchain_part_memory.InMemoryToolchainPart` |
| The ROCm tarball index and installer | `provision.gpu.rocm_vendor_memory.InMemoryTarballIndex` and `InMemoryTarballInstaller` |
| `provision.sushi_packages.wall_clock.IWallClock` | `provision.sushi_packages.wall_clock_memory.ManualWallClock` |
| `provision.sushi_packages.monotonic_clock.IMonotonicClock` | `provision.sushi_packages.monotonic_clock_memory.ManualMonotonicClock` |
| `cmake_driver_port.CMakeDriverPort`, which `cmake_driver.CMakeDriver` keeps | `cmake_driver_memory.MemoryCMakeDriver` holds build trees by path, seeded with `add_tree` or left by a `configure` argv's `-B`, `-G` and `-D` values; it records each command as a `CMakeCall` and answers the exit codes queued with `script`, else 0 |
| `renderer.Renderer` on a terminal | `renderer.TerminalMemoryRenderer` writes to memory as a terminal of a given colour system, width and no-colour flag would; `written()` returns the text |
| `files.Files`, which `backlog.BacklogStore` and `design.DesignStore` take as `files=` | `files_memory.MemoryFiles` holds each file's text by path; a folder exists while a file sits under it |
| `environment.Environment`, which `build_console`, `config.load_appearance` and `ModuleConfig.load` take as `environment=`, beside `files=` | `environment_memory.MemoryEnvironment` holds each variable by name and never reads the process; `ProcessEnvironment` is the default |

None of them starts a process or writes to a terminal, a file or the registry, or reads the real
clock. The one exception to "writes no file" is a hook: `InMemoryGitClient` calls the `materialize`
function it was given for each clone, and a test that needs a checkout on disk makes it there.
Each keeps the promises of its port, which the `<Port>Contract` test class in the port's own test
file checks against the adapter and against the real implementation.
