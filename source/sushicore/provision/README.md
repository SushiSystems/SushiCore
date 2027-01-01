# sushicore.provision

The dependency root, the registry and the doctor every module CLI shares, and the four commands
that drive them: `setup`, `doctor`, `link` and `unlink`. No module needs hub installed to use
them. The designs are [`docs/design/PROVISION/README.md`](../../../docs/design/PROVISION/README.md) and
[`docs/design/STANDALONE_PROVISIONING/README.md`](../../../docs/design/STANDALONE_PROVISIONING/README.md).

## What it owns

| Path | Job |
| --- | --- |
| `home.py` | Resolves the dependency root, its subdirectories and the legacy trees read beside it; `bind_root` is the deprecated binder |
| `dependency_home.py` | `DependencyHome`, the object that holds the provider of the dependency root, and `DEFAULT_HOME`, the one the deprecated `bind_root` sets |
| `registry.py` | Reads and writes `registry.toml`, the record of installed components and their consumers, and seeds it from a tree already on disk |
| `lock.py` | The file lock around every operation that changes the root |
| `host/` | `IHost`, what differs by operating system (links, the root lock, registry paths, display adapters, long paths, CUDA names), with `WindowsHost`, `POSIXHost` and `current_host()`, the one place that picks one |
| `target/` | `ITarget`, what the run's target platform decides (executable names, vcpkg triplet and bootstrap, adapter file names, compiler and manager choice, messages), with `WindowsTarget`, `LinuxTarget` and `target_of(cfg)`, the one place that picks one |
| `target_plans.py` | `TargetPlans`: the plans, or the factories of plans, one dispatch holds, one per target, filled by the modules of the dispatch's plan package so a new target adds files and no table entry; `plan_for(target, home=...)` builds a factory's plan with the home it is given |
| `probe_plan.py`, `probe_plans/` | `IProbePlan` and `PROBE_PLANS`; `windows.py` and `linux.py` find the SYCL compiler and the local tool paths of each target |
| `manager_plan.py`, `manager_plans/` | `IManagerPlan` and `MANAGER_PLANS`; `windows.py` and `linux.py` build the package managers of each target |
| `llvm_plan.py`, `llvm_plans/` | `ILLVMPlan`, `LLVMRequest` and `LLVM_PLANS`; `windows.py` and `linux.py` supply the LLVM the acpp build needs on each target |
| `install_deps_plan.py`, `install_deps_plans/` | `IInstallPlan`, `InstallServices` and `INSTALL_PLANS`; `windows.py` and `linux.py` name the licences and run the install of each target |
| `install_location.py` | `ToolkitInstall` and `ToolkitFinder`, the `locate` contract the GPU backends and the SYCL toolchains share |
| `toolchain_install.py` | `install_toolchains` and `toolchain_licences`: walk the toolchain registry for both install plans, so a plan names no toolchain |
| `uninstall_plan.py`, `uninstall_plans/` | `IUninstallPlan`, `UninstallServices` and `UNINSTALL_PLANS`; `windows.py` and `linux.py` remove the packages and portable tools of each target |
| `links.py` | Makes, reads and removes a directory link: a junction on Windows, a symlink elsewhere |
| `migrate.py` | `migrate`, `rollback` and `finalize`: moves a dependency root to another directory behind a journal, and rolls the move back or finalizes it; re-exports the names below |
| `migration_plan.py` | `plan` and the `Move`, `MigrationPlan` and `PlanProbes` it returns and reads through: what a migration moves, worked out without changing the disk |
| `migration_movers.py` | `RenameMover` and `CopyMover`: take one component to the new root and back, by rename on one volume and by verified copy across volumes |
| `migration_journal.py` | `MigrationJournal`: the steps a migration appends to the new root, read back by a resumed run and a rollback |
| `migration_disk.py` | The path, size and copy helpers a migration shares |
| `tree_removal.py` | `remove_tree` and `discard_tree`: deleting a folder, the read-only files of a git clone included |
| `migration_error.py` | `MigrationError` |
| `user_environment.py` | Reads and writes the user's persistent environment variables: the registry on Windows, one block of `~/.profile` elsewhere |
| `user_environment_memory.py` | `InMemoryEnvironmentKey`, a registry key that holds its values in a dict |
| `fragments.py` | Merges dependency fragments from a caller-supplied source list |
| `fragments_memory.py` | `InMemoryDependencySource`, an `IDependencySource` that serves a list given in memory |
| `closure.py` | Follows a fragment's `depends_on` to each module's checkout |
| `closure_memory.py` | `TableLocator`, a module locator that answers from a table and looks at no folder |
| `selection.py` | Decides which toolchain components a run installs, and which GPU toolkits and adapters those leave out |
| `manifests/` | The shared base fragment, `base.deps.toml`, and the function that returns its path |
| `integrity.py` | Compares a file's SHA-256 with an expected digest |
| `download_verifier.py` | Checks each download of a run against the digest its fragment entry pins, and names the downloads no entry pins; `bind_verifier` is the deprecated binder |
| `download_checking.py` | The `DownloadChecking` protocol: the `verify` and `pinned` calls a download site makes |
| `verifier_slot.py` | `VerifierSlot`, the object that holds the verifier of the current run |
| `packages/` | One file per package manager: `linux_manager.py` holds the Linux contract, and `apt_manager.py`, `dnf_manager.py`, `yum_manager.py`, `pacman_manager.py` and `zypper_manager.py` each hold one manager, with `apt_names.py` translating apt names for the others; then winget, direct download, vcpkg, GitHub releases and `windows_path.py`; `linux.py` is the deprecated module that re-exports the Linux managers; `base_memory.py` holds `InMemoryPackageManager` and its Linux form `InMemoryLinuxPackageManager`, which hold their packages in memory and run no command |
| `process_run.py` | `provision_runner(console)` and `run`: run a command, stream its output through the console they are given and return its exit code; the package managers and `git_client.py` call them |
| `probe.py` | Checks that a binary runs and re-exports the Visual Studio finder and the reading of an adapter's name; it answers the names that moved, with a deprecation warning |
| `toolchain_status.py` | Which SYCL toolchains and which CUDA toolkit this machine holds, and the compiler that starts, the chosen toolchain's first |
| `local_config.py` | The tool paths a probe found, as the settings `setup` writes |
| `machine_devices.py`, `processor_devices.py` | `machine_selection`, the reader of this machine's devices with their [levels](../devices/README.md), put together from the GPUs of each maker, the processor and the user's file |
| `opencl_processors.py`, `opencl_processor_program.py` | `read_opencl_processors`: the processor as each OpenCL driver of the machine reports it, asked in a process of its own |
| `processor_driver.py`, `processor_driver_layout.py`, `processor_driver_windows.py`, `processor_driver_linux.py` | The OpenCL driver of the processor `setup` unpacked: `ProcessorDriver`, where it is, and one `IProcessorDriverLayout` per platform with its file names and how a loader is pointed at it. See "The processor as a SYCL device" below |
| `processor_driver_installer.py`, `processor_driver_state.py`, `processor_stage.py`, `processor_check.py` | The download from PyPI, which driver is in use, the part of an install run that decides, and the `processor` row of `doctor` |
| `download_stage.py`, `download_stages.py`, `nvidia_tools_stage.py` | `DownloadStage`, the contract of a download that no package manager and no toolchain brings; the list of them; and the one that fetches NVIDIA's `ptxas`, libdevice and `cuda.h` for a module whose own fragment pins them |
| `archive_files.py`, `nvidia_licence.py` | Unpacks a downloaded archive, whole or some of its files; the licence every CUDA download asks for |
| `glob_search.py`, `vs_locator.py`, `gpu_vendor.py` | The tool glob tables and lookups, the Visual Studio script finder, and what an adapter's name says: its maker, and whether it is inside the processor |
| `system.py`, `intel_oneapi_repo.py` | The operating-system facts and the bash call, which also answers the deprecated `ensure_intel_oneapi_repo` from `intel_oneapi_repo.py`; the Intel oneAPI apt repository setup |
| `toolchains/` | The `Toolchain` contract and `ToolchainEnv` in `toolchain.py`, one file per toolchain (intel/llvm, AdaptiveCpp, oneAPI, SushiSYCL) each declaring its `Toolchain`, the parts of SushiSYCL's install in `sushisycl_package.py`, `front_end_bundle.py`, `nvidia_tools.py`, `driver_nvidia_tools.py`, which finds what the driver compiles with, and `driver_settings.py`, the contracts of those parts in `sushisycl_parts.py` and `nvidia_tools_provider.py`, `sycl_toolchain.py` with the `SYCLToolchain` contract a build asks, `building/` with one class of it per toolchain, `toolchain_search.py`, the reads of the disk and `PATH` those classes make, `registry.py`, the one table that pairs the two for each name in install order, the `.sushi_toolchain.json` stamp, and `toolchain_licence.py`, which installs a component's licence text under `share/licenses/llvm-sycl/`. Every intel/llvm install that returns a root outside a dry run leaves LLVM's text there, fetched at the stamped tag or the commit the compiler names, or warns once why it could not. A new toolchain adds its two classes, one row in `registry.py`, its CMake files with their line in `SushiSyclToolchains.cmake` (`cmake/README.md`) and, when a path of it can be set, a field in `config.py`; the selection, the checks and the download pins read the table |
| `gpu/` | The GPU backend registry, the CUDA, ROCm and Level Zero locators, the CUDA and ROCm release selection, `cuda_toolkit.py` and `rocm_toolkit.py`, which read what a toolkit on the disk builds for, the adapter builder, and `ToolchainPart`, what a card needs inside the compiler's folders, such as AMD's device libraries; `toolkit_offer.py` says on which systems a maker needs a toolkit and what it costs; `backend_memory.py` holds the in-memory `ToolkitLocator`. `nvidia_devices.py`, `opencl_devices.py` and `amd_topology_devices.py` list a maker's GPUs through its driver and `adapter_devices.py` through the operating system, over one `MachineReadings` |
| `pipeline.py` | `InstallPipeline`; it re-exports `Step`, `StepResult`, `InstallContext` and `ToolchainSelection` for the module CLIs that import them from here |
| `step.py`, `step_result.py`, `install_context.py`, `toolchain_selection.py` | `Step`, `StepResult`, `InstallContext` and `ToolchainSelection`, one file each |
| `pipeline_memory.py` | `ScriptedStep`, a `Step` that answers a scripted result and logs that it ran |
| `machine_actions.py` | `MachineActions`: the calls the install steps make that reach the machine, each replaceable by a test |
| `gpu_stage.py`, `gpu_machine.py`, `adapter_provisioner.py` | `GPUStage` and `provision_adapters_for_run`: the toolkit of each maker with a device at `build` or above, then the adapter builds; `GPUMachine`, the two machine calls they read, which `MachineActions` satisfies; `AdapterProvisioner`, the call that builds one toolchain's adapters |
| `provision_console.py`, `result_console.py`, `doctor_console.py` | The console the install run prints through (`ProvisionConsole`), the one call that ends a command (`ResultConsole`) and the two calls of a doctor report (`DoctorConsole`) |
| `detect_step.py` | `DetectStep`: inventories the tools, the GPUs and the dependencies of the machine and prints the table |
| `inventory_row.py`, `device_rows.py` | The statuses a row of that table carries, and the rows of the GPUs: the level, the toolkit that is here or missing, and the command that changes the level |
| `registered_toolkits.py` | `RegisteredToolkits`, the `DeviceToolkits` of this machine: asks each backend for a toolkit that serves the architectures and tells one a setup installed from one the system owns |
| `toolchain_toolkits.py` | `ToolchainToolkits`, the same port for a module with a toolchain: the tools the toolchain brings for a maker, else that maker's toolkit |
| `install_deps_step.py` | `InstallDepsStep`: installs the missing manifest dependencies, the toolchains and the GPU stage |
| `configure_step.py` | `ConfigureStep`: writes the probed tool paths and the active toolchain to a `ConfigSink` |
| `uninstall_step.py` | `UninstallStep`: removes the packages, tools and config an install run placed |
| `dependency_presence.py` | Tells whether a manifest dependency is installed, by its check command or its package manager |
| `package_lists.py` | `dedup`: a list of package names without repeats, in first-seen order |
| `sinks.py` | `ConfigSink` and its two forms: a workspace's `[tool]` table and a module's `cli/config.local.toml` |
| `sinks_memory.py` | `InMemoryConfigSink`, a `ConfigSink` that records its calls and writes no file |
| `doctor.py`, `doctor_report.py`, `checks.py` | `Doctor`, the report it builds and the stock checks, `standard_checks` among them with a row that warns when ccache is missing; `doctor.py` re-exports `Check`, `CheckResult`, `FunctionCheck`, `Report` and `State` for the module CLIs that import them from here |
| `check.py`, `check_result.py`, `check_state.py`, `function_check.py` | The `Check` contract, the `CheckResult` and `State` it returns, and the `FunctionCheck` that wraps a function |
| `config.py` | The configuration shape the steps read, and a concrete one for a standalone module |
| `default_console.py` | `bind_console`, deprecated: sets the console a `ModuleProvision` without one prints through; `console_or_default`, deprecated: what each public constructor and function that takes `console=` uses when it is left out, with a warning |
| `output_memory.py` | `MemoryConsole`, the in-memory console adapter a test passes to what prints |
| `sushi_sources.py` | Finds a Sushi library's checkout: `<NAME>_DIR`, the sibling, then the fetched copy |
| `pin_chain.py` | Walks the `[sushisystems.<name>]` pins of a chain and finds a library pinned at two versions |
| `git_client.py` | Clones one tag or fetches one commit of a repository, and reads a checkout's HEAD |
| `head_reading.py` | `HeadReading`, what git answered when asked for a checkout's HEAD |
| `head_state.py` | `HeadState`, the outcome of asking git for a checkout's HEAD |
| `git_trust_check.py` | The doctor check that git trusts a module's checkout, and the `safe.directory` command that makes it trust one |
| `pinned_checkout.py` | Fetches a clone at its pinned commit and confirms git's HEAD is that commit |
| `source_pins.py` | Reads the commits and key fingerprints the base fragment pins for the installers |
| `git_client_memory.py` | `InMemoryGitClient`, an `IGitClient` that clones from a table of tags, checks out any commit and runs no git |
| `sushi_fetch.py` | `FetchSushiSourcesStep`, which clones a pinned library and checks its commit |
| `sushi_source_check.py` | The doctor rows `sushi <name>` and `sushi pins` |
| `sushi_setup.py` | The locate fallback, and the pin check, fetch and recheck `setup` runs before the closure |
| `module_checks.py` | Assembles the rows `doctor` runs for a source checkout |
| `commands.py` | `register_provision_commands`: declares the options of the four commands and ends each with one `result` event; re-exports `ModuleProvision` |
| `machine_seams.py` | `MachineSeams`: the package manager, stock check, toolchain and active-compiler reads a module replaces, as one value |
| `module_provision.py` | `ModuleProvision`: what one module CLI hands the shared commands, its config folder among it |
| `module_manifest.py` | The dependency fragment a module declares in its manifest, with the default when it declares none |
| `module_plan.py` | The package managers, the fragment closure and the dependency source of a module |
| `setup_command.py`, `doctor_command.py`, `link_command.py` | The bodies of `setup`, `doctor`, and `link` with `unlink`; each returns an `Outcome` |
| `outcome.py` | `Outcome`, the way a command ended, and `finish`, which sends its one `result` event |
| `sushi_packages/` | Builds each Sushi library once through its own CLI and keeps the result under `<home>/packages`: the key, the source hash, the store, the locks, the builder and the resolver. See "Sushi libraries as packages" below |
| `package_install.py`, `packed_tree.py`, `packing_command.py`, `package_command.py`, `ship_command.py` | `PackageInstaller`, which installs a built tree to a prefix and runs CPack; `PackedTree`, which names the tree that is packed; the one command over both; and its two words, `package` for a library others link and `ship` for programs a person runs |
| `captured_run.py` | The deprecated `CapturedRun`, `capture_command` and `run_command` that `package_install` still re-exports; use `proc.CommandRunner` |
| `steps.py` | The deprecated module that re-exports `DetectStep`, `InstallDepsStep`, `ConfigureStep`, `UninstallStep`, `GPUStage`, `MachineActions` and `refresh_windows_path`; import each from the module named after it |
| `packages/compat.py` | The deprecated `gh_latest_asset`, `gh_latest_asset_including_prerelease`, `gh_latest_release_asset`, `prime_sudo` and `run` that `packages` still exports; use `gh_tagged_asset` or a pinned fragment download, and `process_run.run` |
| `gpu/adapter_builder_compat.py` | The deprecated `CommandRunner` and `SubprocessCommandRunner` of `gpu/adapter_builder.py`; use `BuildStepExecutor` and `SubprocessBuildStepExecutor` |
| `toolchains/adaptivecpp_compat.py` | The deprecated `_confirm_timeout` and `_find_windows_llvm` of `toolchains/adaptivecpp.py`; use the licence consent step and `llvm_plans.windows.find_windows_llvm` |

## What it depends on

`sushicore.workspace` for the workspace file and the link pointer, `sushicore.profile` for the
module's identity, `sushicore.config_base`, `sushicore.deps_fragment`, `sushicore.build_env`,
`sushicore.errors`, and Typer inside `register_provision_commands`.

## Registering the commands

```python
import typer
from sushicore.provision.commands import ModuleProvision, register_provision_commands

app = typer.Typer()

module = ModuleProvision(
    profile=PROFILE,
    project_root=lambda: PROJECT_ROOT,
    load_config=load_config,
    console=lambda: console,
)

register_provision_commands(app, module)
```

`ModuleProvision` takes optional fields beside the three required ones, among them:

| Field | Meaning |
| --- | --- |
| `console` | Returns the console every step and function of the commands prints through; the one the deprecated `bind_console` set when omitted. |
| `extra_checks` | Returns the module's own doctor checks. |
| `fragment` | The fragment's path below the project root; `cli/sushistack.deps.toml` by default. |
| `locate` | Finds the checkout of a module `depends_on` names. A `StackConfig` module passes `locate_sibling`. When `locate` returns None, `sushi_sources.resolve` looks for the module. |
| `git` | Builds the git client that fetches pinned Sushi libraries; a `GitClient` on the module's console by default. |
| `uses_base` | Adds the shared base fragment (gtest, opencl, pkgconf) before the module's own. |
| `panel` | The help panel the commands are listed under. |
| `devices_command` | The command of the CLI that sets the level of a device, such as `sb devices`, which the table of `setup` names; empty where it has none. |
| `purpose_switch` | The [`PurposeSwitch`](../build_purpose/README.md) of the project, which gives `setup`, `package` and `ship` the option `--runs-on`. The config then carries `runs_on`. |
| `is_binary` | Reports a binary install, which gets `doctor` alone. |
| `seams` | A `MachineSeams`: the `managers`, `base_checks`, `toolchains` and `sycl_compiler` callables that replace the real machine reads, passed once. |

Each command takes the console from `ModuleProvision.console` and hands it to the steps and functions it runs. `bind_console` stays one release as a deprecated shim: it sets the console a `ModuleProvision` without one uses, and warns.

## The dependency root

The root is `SUSHISYSTEMS_HOME`, else `~/.sushisystems`; a consumer overrides it with
a `DependencyHome` it passes as `ModuleProvision.home` (the deprecated `home.bind_root(provider)` sets the default one). The home reaches the code that reads the root by construction: the package managers, the probe, manager and LLVM plans, the toolchains and the GPU vendors take `home=` in their constructor, and the free functions of `home.py` take a `home=` keyword. The plan registries hold factories, so `managers_for(cfg, home=...)`, `toolchain_status.active_sycl_compiler(cfg, home=...)` and the toolchains' `install(ctx, env)` build or read with the home of the run. A caller that passes none gets the default home for one more release. Toolchains and vcpkg are looked up across `home.search_roots()`:
the dependency root first, then the folder `SUSHISTACK_DEPS_DIR` names and a legacy
`<workspace>/dependencies` tree. New installs go to the dependency root.
`StackConfig.dependency_roots(root)` puts the tree of the workspace a module sits in, or is
linked to, before those.

## The processor as a SYCL device

The SYCL runtime of intel/llvm reaches the processor through OpenCL, so it needs an OpenCL driver
that runs on it. A module asks for one with a pinned `[intel-opencl-rt]` entry in its fragment, beside
`[tbb]`, `[tcmlib]` and `[intel-cmplr-lic-rt]`, the packages its wheel needs. `setup` first asks the
OpenCL drivers of the machine. It fetches one when all of these hold:

- the toolchain of the run reaches the processor through OpenCL, which its `opencl_processor` says;
- no driver of the machine runs on the processor, and none was fetched before;
- the processor is not `off`;
- the run does not install oneAPI, which brings one.

It then names Intel's two licences, downloads the four wheels from PyPI, checks each digest and unpacks
them into `<home>/toolchains/intel-opencl-rt/`.
Deleting that folder removes the driver, and the next `setup` fetches the pinned version.

`StackBuildEnv` hands a fetched driver to every program a CLI starts. Nothing is registered with the
system and no administrator is needed.

| Platform | How the driver is found | How it finds oneTBB |
| --- | --- | --- |
| Windows | `OCL_ICD_FILENAMES` names `intelocl64.dll`; the registered drivers are read as well | `CL_CONFIG_TBB_DLL_PATH` in the `cl.cfg` beside the driver, which `setup` writes |
| Linux | `OCL_ICD_VENDORS` names the folder `vendors/`, which holds the driver's registration and copies of the registrations in `/etc/OpenCL/vendors` | `LD_LIBRARY_PATH` |

- A variable the caller set is kept, and the fetched driver is then not found through it.
- The OpenCL loader of Windows ignores `OCL_ICD_FILENAMES` in a program run as administrator.
- A program started outside a CLI does not see the driver.
- A driver the Linux system gains later is seen after the next `setup`, which writes `vendors/` anew.

## Moving the dependency root

`migrate.plan(old_root, new_root)` reads the disk and changes nothing. It returns one `Move` per
top-level directory of the old root with its file count and bytes, the free space under the new
root, and `same_volume`. It raises `MigrationError` when the old root is missing or links
elsewhere, when one root lies inside the other, and when the new root already holds a
component's name.

`migrate.migrate(plan, report)` holds the lock at `<new root>/.lock` and takes the components
one at a time. On one volume each is renamed into the new root and journaled `moved`. Across
volumes each is copied to `<name>.partial`, compared with its source by file count and file
size, renamed into place and journaled `copied`; this path needs free space of 1.1 times the
tree. A directory link inside a component is recreated, not followed. Then the old root is
renamed to `<old>.pre-migrate` and a directory link to the new root takes its place. Loose
files at the top of the old root, its `.lock` among them, stay in the aside copy.

The journal is `<new root>/.migrate-journal.jsonl`, one JSON object per line. A run that
stopped goes on from it: finished components are not moved again and a leftover `.partial`
folder is deleted first. A rename that Windows refuses because a file is open raises
`MigrationError` naming the component; what moved before it stays journaled.

`migrate.rollback(old_root, new_root, report)` replays the journal newest first: it removes the
link, renames the aside copy back, renames each `moved` component back and deletes each
`copied` one. A copy is deleted only while the old root still holds the original. A step the
module does not know is skipped, so a caller can record its own steps with
`MigrationJournal(new_root).append(step, **fields)` and read them with `entries()`.

`migrate.finalize(old_root, new_root, report, drop_link=False)` deletes the aside copy and
renames the journal to `.migrate-journal.done.jsonl`, after which a rollback finds nothing.
With `drop_link=True` it also removes the link at the old path. It refuses when the old root is
not a link to the new root, and when there is no aside copy and the link was not asked to go.

`Registry.seed_from_tree(root, consumer)` records what a moved tree holds: each child of
`toolchains`, `tools` and `ur`, and `vcpkg`. The version is the `tag` of the component's
`.sushi_toolchain.json`, else `unversioned`.

## Sushi libraries as packages

A consumer links a Sushi library as a built package, never as a subdirectory of its own tree.
`StackConfig.sushi_packages(root, build_type, options)` returns a `PackageSet`; its `libraries`
keyword limits the resolution to the named libraries and what they depend on; the CLI uses
its `lines()`, `definitions()` and `run_dirs(platform)`. The design and its decisions are in
[`docs/agent/2026_10_26_PREBUILT_SUSHI_PACKAGES/SPEC.md`](../../../docs/agent/2026_10_26_PREBUILT_SUSHI_PACKAGES/SPEC.md).

| File | Job |
| --- | --- |
| `package_request.py`, `library_node.py` | The consumer's request and one library of its chain |
| `source_locator.py`, `closure_walk.py` | Finds each library's checkout and lists the chain, dependencies first, each once |
| `source_state.py`, `configure_inputs.py`, `toolchain_identity.py`, `toolchain_choice.py`, `key_factory.py`, `package_key.py` | The key: source content, configure inputs, compiler identity, SYCL toolchain, the variables the build reads, build type, options, recipe and the packages below |
| `build_tree.py`, `compiler_check.py`, `library_cli.py`, `package_environment.py`, `package_builder.py` | The build in `build/pkg-<id>` through `<cli> build` and `<cli> package`: the CLI of the checkout, its environment and the compiler check |
| `package.py`, `package_store.py`, `package_locks.py`, `package_mirror.py`, `link_publisher.py` | The store under `<home>/packages`, its three locks and the consumer's own copy of a package, whose unchanged files keep their times |
| `wall_clock.py`, `monotonic_clock.py` and their `system_` and `_memory` adapters | `IWallClock`, which the store reads, and `IMonotonicClock`, which the resolver reads; `ManualWallClock` and `ManualMonotonicClock` move only when told to |
| `consumer_build.py` | What a consumer CLI takes from a `PackageSet`: `configure_arguments`, and `RunDirs`, which keeps the run-time folders in the build tree for the commands that run it |
| `package_rules.py`, `consumer_tree.py` | `PackageRules`: the build type, the extra `build` arguments and the GPUs of the packages a tree links. It reads the tree through `IConsumerTree`, which the tree type of a CLI satisfies as it is |
| `forced_packages.py`, `package_choices.py`, `package_resolver.py`, `package_set.py`, `default_resolver.py` | Packages handed to a nested build, the one-key-per-library check, the resolver, its result and its assembly |

The source part of the key is the SHA-256 of the path and bytes of every tracked and every
untracked, not ignored file, without the top-level folders no install copies (`applications/`,
`build/`, `cli/`, `docs/`, `tests/`, `tools/`, `.github/`, named once in `K_EXCLUDED_FOLDERS`),
`build-*/`, `*.md` and the module's `package_exclude`. The dependency fragment
`cli/sushistack.deps.toml` stays in (`K_KEPT_FILES`). A commit that changes only documentation,
the CLI or the tests changes no key. The other parts are
the compiler's identity (the hash of its `--version` and its toolchain tag), for a library that compiles
SYCL the chosen toolchain, its installed build and its compiler, the set variables the fragment
names in `build_environment` with their values, the build type,
the extra `build` arguments, the recipe (`lean-1` and the SushiCore version), the configure inputs
(`cli/config.local.toml`, `vcpkg.json`, `vcpkg-configuration.json`, the vcpkg HEAD and triplet,
the CMake major and minor version) and the key digests of the packages below. So a library's key
contains its dependencies' keys, and a changed SushiRuntime gives SushiBLAS a new key.

`<home>/packages/<name>/<digest>/` holds `prefix/`, `package.stamp.json` and `.used`. The stamp is
written last; a folder without one is never used. An install goes to `<digest>.partial` and is
renamed, with retries on Windows. The store keeps the `package_keep` packages of a library chosen
most recently, and never removes one that the run chose, that a consumer's link points at, or
that a package of another library lists as built against. A removal renames the folder to
`<digest>.trash` first; one that fails is skipped with a warning and retried at the next prune. A
`.partial` folder of another process is removed only after a day.

Three locks, taken in this order and never in another: the checkout lock while a build runs in
that checkout, the key lock while a key is installed, and the consumer's link lock while its link
changes. After the key lock is taken an existing package is reused and nothing is built.

Each consumer has its own link, `<home>/packages/<name>/@<config>-<consumer>`: a directory
junction on Windows, a symlink elsewhere. It is set to the chosen package on every resolution, so
the paths in the consumer's flags do not change when a library's source changes. A nested build
reaches each package its parent hands down through a link of its own,
`@<config>-<library>-package`, so a new package below it recompiles only the files whose headers
changed, and it never moves a link of the library's own trees.

The library CLI is the only door. In the library's checkout the builder runs
`<cli> build --type <t> --build-dir build/pkg-<id> --lean <options>` and
`<cli> package --build-dir build/pkg-<id> --prefix <staging> --no-archive --force`. `<cli>` is the
entry point that the `pyproject.toml` in the checkout's `cli/` folder declares under that name.
`CheckoutCLIFinder` turns it into a command of the consumer's own Python, and `PackageEnvironment`
puts that folder first on `PYTHONPATH`, so the library's CLI is never installed and a command of
that name on `PATH` is never used. The environment also carries `SUSHISTACK_CXX`, one
`<NAME>_PACKAGE` per package below the library, `SUSHISTACK_PACKAGE_NESTED=1` and the chosen toolchain in
`SUSHISTACK_SYCL_<FIELD>`. A CLI reads `<NAME>_PACKAGE` only beside the marker, and refuses a
package of another toolchain or build type. Before each step the compiler check probes the
`CMAKE_CXX_COMPILER` of the tree and refuses one whose identity differs from the key's.

A library with no package and no `cli` in its fragment is refused. A closure in which one library
would appear at two keys is refused naming both digests and both choosers.

## The user's environment

`user_environment.write_user_variable(name, value)` sets a variable for every process the user
starts from then on; `read_user_variable` and `remove_user_variable` complete the set. Each
takes a `store`, and without one uses `default_environment()`. `RegistryEnvironment` writes
`HKEY_CURRENT_USER\Environment` and broadcasts `WM_SETTINGCHANGE`. `ProfileEnvironment` keeps
`export NAME="value"` lines between two marker comments in `~/.profile` and removes the markers
with the last line. Both take what they touch as constructor arguments, the key opener and the
broadcast for one and the file for the other, so a test passes a fake key or a temporary file.

## Probing a compiler

`toolchains/compiler_identity.py` reads the intel/llvm commit a SYCL compiler was built from out of
its version line, which looks like
`clang version 21.0.0git (https://github.com/intel/llvm d5f649b7...)`.

oneAPI installs system-wide, outside the dependency tree. Its class in `toolchains/building/` therefore
looks for `icpx` or `icx-cl` in the known install folders and on `PATH` too, and `setup`, `doctor` and a
build ask that one class.

## Verifying downloads

A fragment entry pins a download with `version`, `url` and `sha256`, the three together. The
installer of a pinned entry (`cmake`, `git`) reads its address from the entry through
`download_verifier.pinned_download(name)` and resolves nothing. The keys, and the table of which
entry pins which file, are in
[`docs/reference/DEPENDENCY_FRAGMENT.md`](../../../docs/reference/DEPENDENCY_FRAGMENT.md).

`integrity.verify_sha256(path, expected)` is the comparison. It raises
`sushicore.errors.DigestMismatchError`, which names the file, the expected digest and the one
found.

Two kinds of download are covered: an archive or installer fetched by
`direct_download.download`, and the oneAPI installer that curl writes to a file on Windows. Each
of those sites calls `download_verifier.verify_download(name, path)` after the download and
before it extracts or runs the file. `name` is the fragment entry: `cmake`, `ninja`, `doxygen`,
`git`, `intel-llvm`, `adaptivecpp`, `oneapi`, `sushisycl`, `cuda-nvcc` or `cuda-cudart`.

The CUDA toolkit is not a fragment entry. Its release is chosen per machine, so no fragment can
pin it. `gpu/cuda_toolkit_installer.py` checks each archive against the SHA-256 that NVIDIA's
own `redistrib_<version>.json` publishes for it, before unpacking. The design is in
[`docs/design/GPU_TOOLKIT_SELECTION/README.md`](../../../docs/design/GPU_TOOLKIT_SELECTION/README.md).

A git clone of third-party code and a signing key are pinned the same way, in the base fragment.
An entry that declares `ref` and `commit` (`vcpkg`, `adaptivecpp`, `unified-runtime`) pins the full
40-hex commit its clone must end at; `ref` records the tag or branch the hash was resolved from and
is never fetched. `source_pins.base_git_pin(name)` reads the pin, `git_client.checkout_commit`
fetches that hash alone and `pinned_checkout.checkout_pinned` confirms that `git rev-parse HEAD`
is the pinned commit, raising `sushicore.errors.CommitMismatchError` when it is not. An existing
vcpkg tree and the compiler commit the adapter build reads are confirmed the same way. An entry
that declares `fingerprint` (`oneapi-apt-key`) pins a signing key:
`intel_oneapi_repo.ensure_intel_oneapi_repo` downloads the key to a file, reads its primary-key
fingerprints with `gpg --show-keys --with-colons`, installs only the pinned key into
`/usr/share/keyrings/` and names that keyring in `signed-by=`. A file without the pinned
fingerprint is refused before anything is installed.

The call
goes to the `DownloadVerifier` it is passed as `verifier=`, else the one the default `VerifierSlot` holds. `run_setup` builds one verifier from
`IDependencySource.digests(platform)` and `downloads(platform)` before the managers, hands it to `module_plan.managers_of(..., verifier=...)`, to `InstallDepsStep(verifier=...)` and to `InstallContext.verifier`. The direct-download manager and the LLVM plan hold it by construction, and the toolchains read `ctx.verifier`. An `InstallDepsStep` built without one builds its own and sets it on the context.

The slot is one object, `download_verifier.DEFAULT_VERIFIER_SLOT`; `bind_verifier` is a deprecated shim over it, the way `home.bind_root` is over `DEFAULT_HOME`. `InstallDepsStep.run` still holds the run's verifier in the slot until the step ends, for installers outside this package that pass no verifier; one called outside that step meets a verifier that pins nothing.

A file whose digest differs is deleted, and nothing between the installer and
`InstallPipeline.run` catches the error, so the install stops there. `sushicore.entry.run`
prints the message and exits 1. The installers catch `Exception` around their downloads and
re-raise this one error first, and `ConfigError`, which a missing pin raises.

A download whose entry pins no digest for the platform is used as before. The verifier logs one
warning per entry on the `sushicore.provision.download_verifier` logger and keeps the names in `unverified()`.
`doctor` has a `download digests` row from `checks.digest_check`: it warns and lists the entries
a run on this platform would download with no pin. `K_DOWNLOADS` holds the
entries each platform downloads; one is listed when a fragment declares it and pins no digest.

## The commands

### `setup`

Installs what the module needs to build and then runs `doctor`. It reads the module's fragment
and, through `[module] depends_on`, the fragment of every module it builds on, found by the
`locate` callable. Before that it clones each library a `[sushisystems.<name>]` pin names and no
`<NAME>_DIR` or sibling provides, and refuses a clone whose HEAD is not the pinned commit. It
never fetches an unpinned module. The pins are described in
[`DEPENDENCY_FRAGMENT.md`](../../../docs/reference/DEPENDENCY_FRAGMENT.md).

A bare `setup` installs one member of each toolchain capability a fragment marks `required`.
For `sycl-toolchain` that is the toolchain the settings choose, `sushisycl` when they name none. Where the
fragment does not declare that one, any declared toolchain on the machine is enough, and with none the
first declared installs. When a declared
dependency is `gpu_only`, setup reads the [levels](../devices/README.md) of the machine's devices and
installs the toolkit of each maker with a device at `build` or above, unless one that serves them is
here already. A GPU at `off` gets none, and the table names the command that adds it where the CLI has one.
A run that is to install no toolkit, such as a CI job, sets `SUSHI_DEVICES=cpu`. With
`--runs-on any-machine` the table and the install also cover the makers without a GPU here, and the
toolkit of each has to serve the architecture its backend names as `any_machine`. A toolkit that fails to install is an error
line, and the others go on.

Setup never accepts a third-party licence for the user. Before anything installs, it names each
licence the run needs (winget's agreements, the Visual Studio Build Tools, Intel oneAPI, the OpenCL
driver of the processor, NVIDIA CUDA) with its link and waits for a yes. A machine-mode run is never asked: without
`--accept-licences` it stops with exit code 2 and lists the licences.

| Option | Effect |
| --- | --- |
| `--dry-run` | Shows the run and changes nothing |
| `--yes` | Answers the LLVM download prompt |
| `--toolchain NAME` | Also installs that toolchain; may be repeated |
| `--accept-licences` | Accepts the third-party licences setup names; a machine-mode run needs it |
| `--runs-on PURPOSE` | `any-machine` installs what a build for every GPU needs, `this-machine` what this one needs; only a module with a `purpose_switch` has it |

| Exit code | When |
| --- | --- |
| 0 | Everything installed and no required check failed |
| 1 | The user answered no to the third-party licences, a fragment is malformed, `depends_on` forms a cycle, two pins of one library differ, a clone failed, a clone is off its pinned commit, the lock timed out, a step failed, a download did not match its pinned SHA-256, or a required check failed |
| 2 | A module named in `depends_on` has no checkout, `--toolchain` names an unknown toolchain, or a machine-mode run needs a third-party licence and `--accept-licences` was not given |

### `doctor`

Checks the build tools, the checkouts of the modules this one builds on, the toolchain
capabilities, the fragments, the OpenCL driver of the processor, the toolchain stamps and the download digests, a `sushi <name>`
row per pinned library naming its source, a `sushi <name>` warning per unpinned module, and the
`sushi pins` row for conflicting pins, then the module's own checks. `--for GROUP` restricts the report to one group: `build`, `test`, `infer` or `eval`.

| Exit code | When |
| --- | --- |
| 0 | No required check failed |
| 1 | A required check failed, a fragment is malformed, or `depends_on` forms a cycle |
| 2 | `--for` names an unknown group |

### `link` and `unlink`

`link` records the module in the workspace's `[modules]` table and writes a `[link] workspace`
pointer into the module's `cli/config.local.toml`; `unlink` removes both. Linking copies
nothing: config loading follows the pointer and layers the linked workspace's `[tool]` table at
read time. `SUSHISTACK_HOME` wins over the pointer, and a pointer to a deleted workspace is
ignored.

The workspace is `--workspace PATH`, else `SUSHISTACK_HOME`, else the first folder above the
project root that holds `.sushistack`.

| Exit code | When |
| --- | --- |
| 0 | The record was written or removed, or `unlink` found nothing to remove |
| 1 | The module's `cli/config.local.toml` could not be edited |
| 2 | No workspace was found |
