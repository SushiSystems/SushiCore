# Changelog

## Unreleased

- 2026-12-27 — hardware_report: Added `full_speed` to a row and to `measurements.csv`, and left slowed rows out of the analysis (breaking): a result stream is version 2, and version 1 is still read (`rules/slow_device.py`).
- 2026-12-27 — hardware_report: Fixed the reason of a skipped row and the facts of a device keeping a user or computer name a program wrote into them (`collect/collector.py`).
- 2026-12-27 — build_env: Changed `StackBuildEnv` to take a `Registry` for `gpu_backends` (breaking); `None`, which meant the registry of the package, is no longer taken (`build_env.py`).
- 2026-12-26 — hardware_report: Fixed a card left out with `--device` being reported as one the benchmarks cannot see (breaking): a report is version 2 and names it, and version 1 is still read (`record/report_file.py`).
- 2026-12-26 — hardware_report: Changed a share below one percent to keep one digit, as 0.03%; the findings had read 0% below half a percent and the page below 0.05% (`analyse/percentage.py`, `assets/format.js`).
- 2026-12-26 — hardware_report: Stopped a benchmark program that writes no new result for `--silence` seconds, 180 by default, and wrote the reason into the report (`source/sushicore/hardware_report/collect/`).

## v0.30.0 — 2026-12-26

- 2026-12-26 — cmake: Fixed a shared library built with `intel-llvm` on Windows shutting SYCL down for the whole program when it was unloaded; it took its `DllMain` from `sycl.lib` (`IntelLlvm.cmake`).
- 2026-12-26 — build_purpose: Added `--runs-on`, `runs_on` and `SUSHI_RUNS_ON`, which say whether a build is made for this machine or for any machine (`purpose_switch.py`, `purpose_rule.py`).
- 2026-12-26 — provision: Added `setup --runs-on any-machine`, which also installs the toolkits of the GPU makers no card here comes from; `purpose_switch` gives a CLI the option (`module_provision.py`).
- 2026-12-26 — cmake: Added `sushi_sycl_portable_devices()`, the devices whose code reaches every GPU a toolchain can serve beside the cards a project is tuned for (`SushiSyclTarget.cmake`).
- 2026-12-26 — provision: Changed `package` to pack the Release tree (breaking); it packed the Debug tree, which `--build-dir build/default-debug` still names (`package_command.py`).
- 2026-12-26 — stack_config: Added `kernel_targets()`, the GPU architectures a build compiles for: those of the devices at `build` or above that a toolkit here serves (`kernel_targets.py`).
- 2026-12-26 — nested_build: Added `SUSHISTACK_GPUS`, with which a library built for another compiles for the GPUs of that build (`package_environment.py`).
- 2026-12-26 — provision: Removed `setup --no-gpu` (breaking); `SUSHI_DEVICES=cpu` in the environment installs no GPU toolkit (`commands.py`).
- 2026-12-26 — provision: Removed the parameter `gpu` of `run_setup` and of `derive` (breaking); the levels of the devices decide (`selection.py`).
- 2026-12-26 — provision: Changed a `gpu_only` dependency to install only when a GPU of the machine is at `build` or above (`install_context.py`).
- 2026-12-26 — app_window: Moved `AppWindow` and `Window` out of `sushicore.map` (breaking), since the hardware report opens its page with them too (`app_window.py`).
- 2026-12-26 — gpu: Kept a CUDA or ROCm the user installed in use when it serves the cards, with no download and no licence question; a newer release replaced it before (`chosen_toolkit_locator.py`).
- 2026-12-26 — setup: Fixed a CUDA being installed with no licence question where one that does not serve the cards was present (`gpu_stage.py`).
- 2026-12-26 — provision: Added `ModuleProvision.devices_command`, the command `setup` names for changing the level of a device (`module_provision.py`).
- 2026-12-26 — provision: Removed the parameter `gpu` of `resolve_local_config`, which nothing read (breaking) (`local_config.py`).
- 2026-12-26 — clean: Moved `tree_size` to a module of its own, `sushicore.tree_size`; `clean_command` still names it (`tree_size.py`).
- 2026-12-26 — setup: Installed the toolkit of each maker with a device at `build` or above and none for a GPU at `off`; the table has a row for every GPU with the command that changes it (`gpu_stage.py`, `device_rows.py`).
- 2026-12-26 — gpu: Chose the CUDA and ROCm releases for the architectures kernels are compiled for, also ones no card here has; the cards of the driver decided before (`chosen_toolkit_locator.py`).
- 2026-12-26 — devices: Named the toolkit a device still needs and the folder of one no kernel needs any more in `<cli> devices` (`device_chooser.py`, `registered_toolkits.py`).
- 2026-12-26 — provision: Removed the two GPU vendor fields of `InstallContext` (breaking); `devices` holds every device with its level (`install_context.py`).
- 2026-12-26 — provision: Removed the two GPU vendor calls of `MachineActions` (breaking); `read_devices` reads every device (`machine_actions.py`).
- 2026-12-26 — provision: Removed `detect_gpu_vendor`, `discrete_vendors` and `other_discrete_vendors` (breaking); use `machine_selection()` (`gpu_vendor.py`).
- 2026-12-26 — provision: Removed `classify_display_adapters` (breaking); `AdapterDevices` lists the GPUs the operating system names (`gpu_vendor.py`).
- 2026-12-26 — provision: Removed `install_gpu_stack` (breaking); the GPU stage asks each backend itself (`gpu_stage.py`).
- 2026-12-26 — provision: Removed the `gpu` key of `components()` (breaking); the levels of the devices decide which toolkits are installed (`selection.py`).
- 2026-12-26 — map: Fixed a link only one branch of an `if()` lists being reported as undeclared; a variable holds what every branch sets (`source/sushicore/map/script_variables.py`).
- 2026-12-26 — layering: Fixed a module named through a CMake variable being read as the variable's name, so an optional dependency was reported (`check_layering.py`).
- 2026-12-26 — provision: Added `register_ship_command`: `ship` packs the programs of a repository, and `package` now names the build that makes a missing tree (`packing_command.py`).
- 2026-12-26 — command_surface: Added `register_devices_command`: lists the devices of a machine, sets one by name or all of them in a picker, and keeps the choice for every Sushi program (`device_chooser.py`).
- 2026-12-26 — devices: Added `sushicore.devices`: one level for each device of a machine, an automatic rule, the file `devices.txt`, and the variable `SUSHI_DEVICES` (`source/sushicore/devices`).
- 2026-12-26 — gpu: Added a list of every maker's GPUs and the processor with name, kind, architecture, memory and ids, on Windows and Linux, also without a driver (`machine_devices.py`).
- 2026-12-26 — cmake: Fixed a program for several NVIDIA cards loading the image of the wrong one: DPC++ gets one image, for the oldest, and SushiSYCL still one per card (`Dpcpp.cmake`).
- 2026-12-26 — cmake: Added `sushi_sycl_takes_device()` and `sushi_sycl_spell_devices()`, which tell whether the compiler knows a card and which images a list of cards gets (`SushiSyclTarget.cmake`).
- 2026-12-26 — cmake: Fixed a card newer than the compiler, such as an RTX 50, stopping the build; it gets the newest NVIDIA image the compiler can name (`Dpcpp.cmake`).
- 2026-12-26 — gpu: Fixed cards named without their maker, such as `GeForce RTX 3080` or `Arc B580`, and the GPUs of processors being taken for the wrong kind (`gpu_vendor.py`).
- 2026-12-26 — gpu: Added ROCm on Windows: `setup` installs the release the AMD card needs and builds the HIP adapter into the toolchain, as on Linux (`provision/gpu/rocm.py`).
- 2026-12-26 — packages: Added the GPU architectures a build compiles for to the key of a SYCL package, so a new card or another choice of devices is another package (`package_key.py`).
- 2026-12-26 — gpu: Added AMD's device libraries to the SYCL compiler's own folder, the newest its LLVM reads, so a build names no path (`rocm_device_libraries.py`).
- 2026-12-26 — build_env: Added the GPU toolkits to the environment of every build and run, so a program finds the HIP runtime and a configure finds ROCm with no option (`build_env.py`).
- 2026-12-26 — build_env: Fixed a tree keeping the variables of the shell that first built it; the snapshot holds only what the script changed (`build_env.py`).
- 2026-12-26 — gpu: Fixed `setup` finding no NVIDIA card with a driver whose `nvidia-smi` prints `CUDA UMD Version`, such as 621.47, and so installing no CUDA (`cuda_hardware.py`).
- 2026-12-26 — setup: Added the toolkits of every maker with a discrete card in the machine; one maker was served before (`gpu_stage.py`, `gpu_vendor.py`).
- 2026-12-26 — gpu: Fixed the adapter build on Linux, which looked for its libraries in `bin` and found none (`adapter_builder.py`).
- 2026-12-26 — gpu: Fixed the driver packages of Intel cards on Linux, whose apt package `level-zero` does not exist, and installed them on Fedora, Arch and openSUSE too (`level_zero.py`, `apt_names.py`).
- 2026-12-26 — gpu: Fixed a machine with AMD cards of two families getting no ROCm; it gets the release of the strongest card and a warning that names the others (`rocm_selection.py`).
- 2026-12-26 — setup: Fixed CUDA being installed with no question when NVIDIA is the second maker of a machine; each backend states its own licence (`backend.py`).
- 2026-12-26 — gpu: Fixed `setup` ending without an error when a GPU toolkit could not be installed; it names the maker whose kernels are not compiled (`chosen_toolkit_locator.py`).
- 2026-12-26 — packages: Removed the property `automates_gpu_sdk` of the Linux package managers (breaking); every distribution installs the GPU toolkits (`linux_manager.py`).
- 2026-12-26 — cmake: Gave AMD kernels on Windows the wide characters of the device libraries, and staged the HIP adapter and `umf` beside a program (`Dpcpp.cmake`).
- 2026-12-26 — hardware_report: Added the `report` command group: runs a project's benchmarks on every device of a machine, writes one file, and compares the files of many machines (`source/sushicore/hardware_report`).
