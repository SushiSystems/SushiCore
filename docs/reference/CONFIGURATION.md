# Configuration

**Describes:** `source/sushicore/config.py`, `source/sushicore/aliases.py`, `source/sushicore/build_admission.py`, `source/sushicore/module_config.py`, `source/sushicore/profile.py`, `source/sushicore/config_base.py`, `source/sushicore/provision/config.py`, `source/sushicore/provision/gpu/cuda_vendor.py`, `source/sushicore/provision/gpu/rocm_vendor.py`, `source/sushicore/provision/home.py`, `source/sushicore/provision/sushi_packages/default_resolver.py`, `source/sushicore/provision/sushi_packages/forced_packages.py`, `source/sushicore/provision/sushi_packages/package_environment.py`, `source/sushicore/provision/sushi_sources.py`, `source/sushicore/provision/target/windows.py`, `source/sushicore/provision/vs_locator.py`, `source/sushicore/stack_config.py`, `source/sushicore/terminal_background.py`

What SushiCore reads from a CLI's config files and from the environment.

## The `[cli]` table

A CLI hands `build_console` its config files, low to high precedence. By convention they are
`cli/config.toml` and `cli/config.local.toml` in the repository the CLI builds; the second is
machine-local and not committed. Only the `[cli]` table is read for appearance.

```toml
[cli]
theme = "default"      # default | sushiweb | mono | muted, or a name registered on the ThemeRegistry given to build_console
icons = "text"         # text | emoji | minimal | none, or a name registered on the IconRegistry given to build_console
color = "auto"         # auto | always | never
background = "auto"    # auto | dark | light

[cli.colors]           # optional, merged onto the theme preset
error = "bold red on white"

[cli.icon_overrides]   # optional, merged onto the icon preset
warn = "!!"

[cli.windows]          # optional, same keys, wins on that platform
icons = "minimal"
```

`build_console`, `load_appearance` and `ModuleConfig.load` read the process environment and the disk
unless the caller passes `environment=` (an `Environment`) or `files=` (a `Files`); the in-memory
adapters are `MemoryEnvironment` and `MemoryFiles`.

The platform table is named after `platform.system()` in lower case: `windows`, `linux` or
`darwin`.

| Key | Effect |
| --- | --- |
| `theme` | The style tokens: `info`, `success`, `warn`, `error`, `cmd`, `header`, `panel_border`, `rule_line`, `muted` |
| `icons` | The prefix before a line, such as `[INFO]` in the `text` set |
| `color` | `auto` colours a TTY and nothing else |
| `background` | Whether the logo gets its white glow; `auto` reads `COLORFGBG` and otherwise leaves the glow off |

## The `[tool]` table

`ToolConfig`, the config every module CLI loads with `load_tool_config`, keeps the host build-tool
paths and the settings every CLI shares. It is layered like `[cli]`: each file in order, then the
platform table `[tool.<platform>]`, then the variable the CLI maps to the key.

```toml
[tool]
build_jobs = 0         # 0 or absent: the default of the command
```

| Key | Effect |
| --- | --- |
| `build_jobs` | The job count of `build`, and the most jobs of `test`, when `--jobs` is not given. The default is the hardware threads less four, at least one; a CLI whose own `build` passes `hardware_threads` as the default compiles with all of them. A value that is not a whole number of 0 or more is a `ConfigError` that names the key |
| `cxx`, `generator` | The C++ compiler and the CMake generator; an empty `cxx` leaves the choice to the module |
| `cmake_exe`, `ctest_exe`, `ninja_exe`, `ccache_exe`, `doxygen_exe`, `rc_exe`, `pkgconf_exe`, `vs_vcvars` | The path of the tool the key names; an empty one is looked up |
| `use_vcpkg`, `vcpkg_root`, `vcpkg_triplet` | Whether a build uses vcpkg, its folder and its triplet |

A module that compiles SYCL reads these too. `<cli> toolchain` writes the first one, and
[the SYCL toolchains](../architecture/SYCL_TOOLCHAINS.md) says how each toolchain is found.

| Key | Effect |
| --- | --- |
| `toolchain` | The SYCL toolchain: `intel-llvm` (the default), `adaptivecpp`, `oneapi` or `sushisycl`; another value stops the command with the list |
| `llvm_root`, `acpp_exe`, `icx_compiler`, `oneapi_root`, `sushisycl_root` | The path of a toolchain's folder or compiler, read before the installed ones |
| `package_keep` | How many built packages of one Sushi library the store keeps, 3 by default |

## Precedence

Low to high:

1. The built-in preset.
2. Each config file in the order given, so `config.local.toml` wins over `config.toml`.
3. `SUSHI_CLI_THEME`, `SUSHI_CLI_ICONS`, `SUSHI_CLI_COLOR`, `SUSHI_CLI_BACKGROUND`.
4. `NO_COLOR`, which forces `color = "never"` whenever it is set.

## Bad values

| Value | Result |
| --- | --- |
| A config file that is not valid TOML | `ConfigError`, which the entry point prints as one line with exit code 1 |
| An unknown `theme`, `icons`, `color` or `background` value, from a file or from the environment | Falls back to `default`, `text`, `auto` or `auto`, and the console prints one warning that names the value and the known ones |

## Environment variables

| Variable | Read by | Meaning |
| --- | --- | --- |
| `SUSHI_CLI_THEME`, `SUSHI_CLI_ICONS`, `SUSHI_CLI_COLOR`, `SUSHI_CLI_BACKGROUND` | `config.py` | Override the `[cli]` key of the same name |
| `NO_COLOR` | `config.py` | Turns colour off |
| `COLORFGBG` | `terminal_background.py` | Tells a dark terminal from a light one when `background` is `auto` |
| `SUSHI_DEVICES` | `devices/selection_reader.py` | Names the devices of one command, such as `3080,cpu`, or a rule, `auto` or `all`; outranks the file `devices.txt` |
| `SUSHISTACK_HOME` | `module_config.py`, `stack_config.py`, `provision/` | Names the workspace; wins over a module's `[link]` pointer |
| `SUSHISYSTEMS_HOME` | `provision/home.py` | Names the dependency root; the default is `~/.sushisystems` |
| `SUSHISTACK_DEPS_DIR` | `provision/home.py`, `stack_config.py` | Names a legacy dependency tree to read; for a build it is the only dependency root while set |
| `<NAME>_DIR` | `provision/sushi_sources.py`, `stack_config.py` | Names the checkout of the Sushi library `<name>`, pinned or not, such as `SUSHILOG_DIR`; wins over the sibling and the fetched copy when the folder exists |
| `SUSHISTACK_PACKAGE_KEEP` | `provision/sushi_packages/default_resolver.py` | How many built packages of one Sushi library the store keeps; wins over the `package_keep` config field, whose default is 3. A value that is not a whole number, or is below 1, is refused |
| `SUSHISTACK_PACKAGE_NESTED` | `provision/sushi_packages/package_environment.py` | Set to `1` by sushicore in the environment of a library build it runs; a `<NAME>_PACKAGE` variable is honoured only beside it |
| `<NAME>_PACKAGE` | `provision/sushi_packages/forced_packages.py` | The install prefix of the built package of the Sushi library `<name>`, handed to a nested library build; ignored with a warning without `SUSHISTACK_PACKAGE_NESTED` |
| `SUSHISTACK_CXX` | `provision/sushi_packages/package_environment.py` | The consumer's compiler, handed to a library CLI that builds a package; the CLI uses it in place of its configured compiler |
| `SUSHISTACK_GPUS` | `nested_build.py` | The GPU architectures the consumer compiles for, such as `amd:gfx1200;nvidia:sm_86` or `none`, handed to a library CLI that builds a package; it wins over the choice of devices. sushicore sets it and removes one it finds |
| `<PREFIX>_SYCL_TOOLCHAIN` | `profile.py` | Chooses the SYCL toolchain of one CLI, such as `SB_SYCL_TOOLCHAIN=sushisycl`, over its files |
| `SUSHISTACK_SYCL_<FIELD>` | `nested_build.py` | The chosen toolchain and the settings that name its files, such as `SUSHISTACK_SYCL_TOOLCHAIN`, handed to a library CLI that builds a package; it wins over every other layer of that CLI. sushicore sets them and removes those it finds, so nobody else does |
| `PYTHONPATH` | `provision/sushi_packages/package_environment.py` | In the environment of a library build, the `cli/` folder of that library comes first, so Python imports the library's CLI from its checkout |
| `<PREFIX>_<TOOL>` | `profile.py` | Overrides one tool path or build setting of one CLI, such as `SR_CMAKE`; the prefix is `ModuleProfile.env_prefix` |
| `CMAKE_BUILD_PARALLEL_LEVEL` | `build_admission.py` | The hardware threads `default_jobs` counts, when it is a whole number above 0; otherwise the processor's threads. `hardware_threads` counts them the same way |
| `VSINSTALLDIR` | `provision/target/windows.py` | Set in a Visual Studio developer shell; the Windows target takes MSVC from it |
| `ProgramFiles`, `ProgramFiles(x86)` | `provision/vs_locator.py` | Where the Visual Studio locator looks for an installation |
| `<PROGRAM>_NO_DEPRECATION_NOTICE` | `aliases.py` | Set to `1`, silences the notice an old command spelling prints |
| `CUDA_PATH`, `ROCM_PATH` | `provision/gpu/`, `build_env.py` | Where the CUDA and ROCm locators look first; each install writes its variable to the user's variables. A build and a run get `ROCM_PATH` and the folders of that toolkit without it, and keep the caller's value |
| `SUSHISYSTEMS_ROCM_RELEASE` | `provision/gpu/rocm_vendor.py` | Installs this ROCm release, a prefix such as `7.12`, or a full label such as `7.12.0-gfx110X-all`, in place of the one chosen from the hardware |
| `SUSHISYSTEMS_CUDA_RELEASE` | `provision/gpu/cuda_vendor.py` | Installs this CUDA release, or the newest one it prefixes such as `12.6`, in place of the one chosen from the hardware |
