# Provision: one dependency root, one setup command, one doctor

**Status:** Shipped — 2026-10-30
**About:** A Sushi module installs its build tools into one dependency root with setup and checks them with doctor, on any machine.
**Modules:** none

## Problem

Every Sushi Systems repository must build after one command on any machine. In SushiStack,
`hub install` does that. SushiTrack and SushiDSP are deliberately not tied to hub, so they have
no such command: `st` has a hand-written `doctor` and no installer, `sd` has a `setup` that
reads its fragment but installs nothing into a shared place.

## Solution

The machinery hub already has moves into sushicore, gets one dependency root per machine, and lets
every module CLI expose the same `setup`, `doctor`, `link` and `unlink` commands without
depending on hub.

| Question | Decision |
| --- | --- |
| Where dependencies install | `~/.sushisystems/` (`%USERPROFILE%\.sushisystems` on Windows), overridable with `SUSHISYSTEMS_HOME`. |
| Does hub use the same root | Yes. Hub stops installing into `<workspace>/dependencies/`. One tree per machine. |
| Where the code lives | A subpackage of sushicore, `sushicore.provision`. Not a separate package, not hub as a library. |
| Must hub be installed for a module to link | No. sushicore owns the reader and writer of `workspace.toml`. |
| What linking means | Record the module under `[modules]` and layer the workspace's `[tool]` selection into its config. Sharing already happens without linking. |
| Breaking hub | Only in phase 2, announced to the owner first, after SushiEngine work is paused. |
| Local breakage | None allowed. Old absolute paths keep resolving through a junction until nothing uses them. |

## Literature review

None.

## Design

### Sub-projects

This spec covers sub-project 1 in full and fixes the boundaries sub-projects 2 and 3 build on.
Each gets its own plan.

1. `sushicore.provision`: the moved machinery, the dependency root, the doctor framework, the
   `workspace.toml` owner and the CLI command registration.
2. Hub migration: hub consumes `sushicore.provision` and moves its tree to `~/.sushisystems/`
   (phase 2 below).
3. Module adoption: `st` and `sd` gain `setup`, `doctor`, `link`, `unlink`; `st` drops its own
   `proc.py`, `services/discovery.py`, the CMake driving in `services/build.py` and
   `services/tests.py`, and the vcvars snapshot in `env.py`, for the sushicore equivalents
   `sd` already uses. `sr`, `se`, `sa` and `sb` gain `doctor`.

Out of scope, recorded in `docs/backlog/README.md`: the build, test, package and deploy
scaffold that `sushiai/cli/.../services/project.py` and `sushiblas/cli/.../services/project.py`
each carry.

### Package layout

Lower layers never import higher ones. Each file has one job.

| Path | Job |
| --- | --- |
| `provision/home.py` | Resolves the dependency root and its subdirectories. |
| `provision/registry.py` | Reads and writes `registry.toml`, the record of installed components. |
| `provision/lock.py` | The file lock around every mutating operation. |
| `provision/fragments.py` | Merges dependency fragments from a caller-supplied source list (`IDependencySource`). |
| `provision/packages/` | `IPackageManager` and one file per manager: apt, dnf, yum, pacman, zypper, winget, direct download, vcpkg. |
| `provision/probe.py` | Finds tools on this machine: vcvars, oneAPI, cmake, ninja, doxygen, compilers. |
| `provision/toolchains/` | `intel_llvm.py`, `adaptivecpp.py`, `oneapi.py`, `stamp.py` for `.sushi_toolchain.json`, and `toolchain_licence.py`, which installs each toolchain component's licence text under `share/licenses/`. |
| `provision/gpu/` | Backend spec and registry, CUDA, ROCm and Level Zero locators, CUDA and ROCm release selection, the parts a card needs inside the toolchain, adapter builder, Windows elevated-installer helpers. A spec's `adapter_patches` name files under `provision/gpu/patches/`; the builder applies them with `git apply` after the fetch and before the configure, skips one a reused source already holds, and stamps the adapter as `<commit>+p<sha256[:12]>` of the patch contents, so a toolchain stamped with the bare commit is rebuilt. On Windows the build compiles with the toolchain's `bin/clang-cl.exe` and links with `bin/lld-link.exe`, under the vcvars environment. |
| `provision/pipeline.py` | `StepResult`, `Step`, `InstallContext`, `InstallPipeline`. |
| `provision/machine_actions.py` | `MachineActions`, the machine calls the steps share. |
| `provision/gpu_stage.py` | `GPUStage` and `provision_adapters_for_run`. |
| `provision/detect_step.py`, `install_deps_step.py`, `configure_step.py`, `uninstall_step.py` | The shared steps, one per file: `DetectStep`, `InstallDepsStep`, `ConfigureStep`, `UninstallStep`. |
| `provision/sinks.py` | `ConfigSink` and its two implementations: workspace `[tool]` and a module's `cli/config.local.toml`. |
| `provision/doctor.py` | `Check`, `CheckResult`, `Doctor`. |
| `provision/checks.py` | Stock checks every module can register. |
| `provision/commands.py` | `register_provision_commands(app, profile, extra_checks)`. |
| `workspace.py` (existing) | Gains the `[modules]` reader and writer, moved from hub's `services/links.py`. |

Two things change shape on the way in:

- `InstallContext` carries hub's SYCL options as loose fields (`oneapi`, `install_intel_llvm`,
  `install_acpp`, `gpu_vendor` and more). They become one `ToolchainSelection` value. A module
  with no SYCL options passes an empty selection.
- `ConfigureStep` writes `workspace.toml` directly. It writes to a `ConfigSink` instead, so the
  step does not know where its result goes. Hub passes the workspace sink, a standalone module
  passes its own.

Stays in hub: the module catalog, `hub add`/`sync`/`update`, workspace-wide fragment discovery
(hub builds the source list and hands it to `fragments.py`), the per-module readiness report,
`VerifyStep`, releases, Sushi Account, and hub's composition root in `setup/factory.py`.

### The dependency root

```
~/.sushisystems/
  registry.toml
  .lock
  toolchains/<name>/<version>/
  tools/<name>/<version>/
  vcpkg/
  ur/<vendor>-<llvm-commit>/
```

1. Directories are addressed by version. When a second module asks for a version that is
   already installed, nothing downloads. Different versions sit side by side.
2. A fragment states the requirement: a name and either a version or "any". The resolver takes
   an installed match first and installs only when none exists. The chosen path goes to the
   module's config through its sink, so pinning one module never moves another.
3. `registry.toml` records each component's name, version, path, source, install time and
   consumers. `remove` deletes a component only when no other consumer remains.
4. Install and remove hold `.lock`. The registry is written to a temporary file and renamed, so
   readers need no lock. Two terminals running `setup` at once are safe.
5. System packages from apt or winget are recorded as detected, never owned or removed.
6. Each toolchain keeps its `.sushi_toolchain.json` stamp. If the registry is lost, the stamps
   rebuild it. `doctor` reports any disagreement between the two.

### Doctor

A `Check` has a name, a group, a `required` flag and `run(ctx) -> CheckResult`. A
`CheckResult` holds a state (`ok`, `warn`, `fail`, `skip`), a detail line and `fix`, the one
command that resolves the problem.

Groups name the job a check guards: `build`, `test`, `infer`, `eval`. `<prog> doctor` runs
every group; `<prog> doctor --for infer` runs one. A failed required check sets exit code 1.
Output is the Rich table, or with `--json` the contract's `result` event.

`checks.py` supplies python, cmake, ctest, ninja, the C++ compiler (MSVC, Clang and GCC, each
reported when found), git, fragment status and toolchain stamps. A module registers its own:
SushiTrack adds the `yolox` submodule, `torch`, `torchvision`, `opencv-python` and
`pycocotools` to `infer`, and TrackEval, `numpy` and `scipy` to `eval`.

### Module commands

`register_provision_commands(app, profile, extra_checks)` adds four commands, so every module
CLI has the same ones.

| Command | Effect |
| --- | --- |
| `<prog> setup` | Detect, install the module's fragment and its `depends_on` into the root (skipping what is present), write the selection to `cli/config.local.toml`, run `doctor`. Takes `--dry-run` and `--yes`. |
| `<prog> doctor [--for GROUP]` | Read-only health report. |
| `<prog> link` | Record the module under `[modules]` in the workspace's `workspace.toml` and layer that file's `[tool]` table into the module's config. Works without hub installed. |
| `<prog> unlink` | Remove the record. Deletes nothing on disk. |

`hub doctor` and `hub install` run the same `Doctor` and pipeline over the workspace-wide
source list.

### Migration

#### Phase 1: nothing breaks

Covers sub-projects 1 and 3.

- `sushicore.provision` ships. Hub imports it through thin re-export modules at its old import
  paths, and its `deps_dir` still points at `<workspace>/dependencies/`.
- `home.py` reads both roots while the move is pending: a component missing from
  `~/.sushisystems/` but present in the legacy workspace tree counts as installed and is not
  downloaded again.
- `st` and `sd` gain their four commands. `sr`, `se`, `sa` and `sb` gain `doctor` only; their
  build paths do not change.

#### Phase 2: hub's tree moves

The owner is told before this starts and pauses SushiEngine work first.

1. Inventory: every component under `dependencies/`, and every `CMakeCache.txt`,
   `workspace.toml` and `config.local.toml` holding an old path, listed for the owner.
2. `hub migrate --dry-run` prints each move and touches nothing.
3. Each component moves on its own: a rename on the same volume, otherwise copy and verify.
   Every step goes to a journal; `hub migrate --rollback` replays it in reverse.
4. The old `dependencies/` path becomes a junction (a symlink on Linux) to the new root, so
   every existing absolute path still resolves. What is left of the old folder is kept as
   `dependencies.pre-migrate` until `hub migrate --finalize` deletes it.
5. Each module's `doctor` and build run through its own CLI, and the output goes to the owner.
6. Later and separately: configs are rewritten to the new paths and build trees reconfigured.
   The junction goes only when no file names the old path, with the owner's approval.

The engine as built:

- The target is any directory: `hub migrate --to PATH`, and `~/.sushisystems` without `--to`.
- `provision/links.py` makes the link, `provision/migrate.py` holds steps 2 to 4 with
  `plan`, `migrate`, `rollback` and `finalize`, and `Registry.seed_from_tree` records the moved
  components. `finalize(..., drop_link=True)` also removes the link, which is the engine's half
  of step 6.
- `provision/user_environment.py` writes `SUSHISYSTEMS_HOME` for the user when the target is
  not the default, and hub rewrites the `[tool]` paths of its `workspace.toml` to the new root.
  The build caches and each module's `config.local.toml` are not rewritten.
- The module's behaviour is in `sushicore/provision/README.md`, "Moving the dependency root".

### Testing

`provision` has unit tests with fake package managers and a temporary `SUSHISYSTEMS_HOME`: the
resolver reuses an installed version, installs a missing one, and keeps two versions apart;
`remove` keeps a component that still has a consumer; two processes contend for the lock.
Migration runs against real temporary directory trees, junction included, with a rollback test
that interrupts the move halfway.

A test reaches the machine through a value it passes in and never through a patch of a function of this
package (owner's rulings of 2026-11-05 and 2026-11-10). Every such parameter has a default that reads the
real machine, and a module gives its own as one `MachineSeams`. The in-memory adapter of a port stands
beside it in `<port>_memory.py`, where the CLI tests of the other repositories import it too. Five tests
still patch a function of the package, because its caller takes no value in its place:
`test_commands.py` (`_toolkit_present`), `test_direct_download.py` (`is_removable_root`),
`probe_plans/test_windows.py` (`found_vcpkg_dir`), `test_adaptivecpp.py` (`vendor_llvm_windows`) and
`test_tree_removal.py` (`remove_tree`).

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | `sushicore.provision` ships, hub re-exports it at its old paths, `st` and `sd` gain the four commands, `sr`, `se`, `sa` and `sb` gain `doctor` | built |
| 2 | Hub's tree moves to the dependency root: `hub migrate` with `plan`, `migrate`, `rollback` and `finalize`; the owner's real move is kept outside the repository | built |

### Work

<!-- work:begin -->
No open work.
<!-- work:end -->

## Open questions

- Steps 1 and 5 of phase 2 on the owner's machine, and the rest of step 6, have not run.
- `sushiruntime/cli/build/lib/` holds a stale copy of an old `setup/` package. It is not ours to
  delete without approval.
