# Changelog

## Unreleased

- 2026-12-30 — cmake: Added `sushi_sycl_brings_gpu_tools()`, by which a build on SushiSYCL compiles for an NVIDIA GPU on a machine without the CUDA toolkit (`SushiSyclTarget.cmake`).

## v0.32.0 — 2026-12-30

- 2026-12-30 — provision: Added the install of SushiSYCL to `setup --toolchain sushisycl`: the package of its release, a clang++ 23 and, for an NVIDIA GPU, three files of CUDA (`sushisycl.py`).
- 2026-12-30 — provision: Changed the `intel-llvm` pin from a nightly to the release v7.2.1, whose clang 23 compiles SushiSYCL's kernels (`base.deps.toml`).
- 2026-12-30 — provision: Fixed `setup` installing nothing when the settings choose the first toolchain a module declares and the machine held another one (`selection.py`).
- 2026-12-30 — provision: Changed `Toolchain`: a class of it now declares `own_tools`, `renews` and `loads_adapters`, by which a run leaves out GPU toolkits and adapters it does not need (`toolchain.py`).
- 2026-12-30 — provision: Changed `setup` and `doctor`: Intel's OpenCL driver is fetched and asked for only where the toolchain reaches the processor through one, which its new `opencl_processor` says (`processor_stage.py`).
- 2026-12-30 — provision: Added `ToolchainToolkits`, by which a build on SushiSYCL compiles for an NVIDIA GPU with the fetched tools and no CUDA toolkit, and `settings=` of `machine_device_chooser` (`toolchain_toolkits.py`).
- 2026-12-30 — provision: Changed `DetectStep` and `InstallDepsStep`, which take `stages` in place of `processor`, one for each download beside the packages and the toolchains (`download_stage.py`).
- 2026-12-30 — provision: Added the fetch of NVIDIA's `ptxas`, libdevice and `cuda.h` for a module whose own fragment pins them (`nvidia_tools_stage.py`).
- 2026-12-30 — provision: Fixed a Linux run not asking for the licences of the toolchains it installs (`install_deps_plans/linux.py`).
- 2026-12-28 — map: Replaced the dots and lines of the window with boxes placed by dependency, a Matrix and a **Focus** button (`assets/`).
- 2026-12-28 — map: Removed moving a dot by dragging it, and the buttons **Tests**, **Arrows**, **All links**, **Reset** and depth from the window; the tests are always on the map (`assets/`).
- 2026-12-28 — map: Added nine rules to `map problems`, twelve in all, each with its reason and remedy, among them unused libraries, headers only tests include and modules that change together (`rules/`).
- 2026-12-28 — map: Changed `map problems --check`: it now also fails on upward dependencies, private headers and file cycles, and never on waste or advice (`problem_finder.py`).
- 2026-12-28 — map: Added `map brief`, which tells an agent or a person what to know before changing a module (`module_brief.py`).
- 2026-12-28 — map: Added a module name and the options `--json` and `--rule` to `map problems`; `--all` now also prints every line of a finding (`problem_report.py`).
- 2026-12-28 — tools: Added a module graph checker to `check`: it fails on modules or headers that include each other in a circle and on an include of another module's private header (`check_module_graph.py`).
- 2026-12-28 — map: Added `tools/accepted_findings.toml`, the list of findings a repository keeps on purpose, each with its reason (`accepted_findings.py`).
- 2026-12-28 — map: Added the packages and imports of a Python repository to the map (`python_packages.py`).
- 2026-12-28 — provision: Deprecated `sushicore.provision.gpu.compiler_identity`; `read_intel_llvm_commit` is in `sushicore.provision.toolchains.compiler_identity` (`compiler_identity.py`).
- 2026-12-28 — tools: Deprecated `sushicore.tools.unlinked.vendored`; `is_vendored_path` and `K_VENDORED_SEGMENTS` are in `sushicore.vendored_paths` (`vendored_paths.py`).
