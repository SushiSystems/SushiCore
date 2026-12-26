# test_adapter_builder.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The adapter builder fetches, configures, builds and stamps a Unified Runtime adapter."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import logging
import os
import shutil
import tempfile
import typing
from pathlib import Path

import pytest

from sushicore.fragment_types import GitPin
from sushicore.provision.dependency_home import DEFAULT_HOME
from sushicore.provision.config import ProvisionSettings
from sushicore.provision.gpu.adapter_builder import AdapterBuilder
from sushicore.provision.gpu.adapter_builder_memory import InMemoryBuildStepExecutor
from sushicore.provision.git_client_memory import InMemoryGitClient
from sushicore.provision.toolchains.stamp import TOOLCHAIN_STAMP

_COMMIT = "d5f649b706f63b5c74e1929bc95db8de91085560"
_OTHER_COMMIT = "0123456789abcdef0123456789abcdef01234567"
_PIN = GitPin("unified-runtime", "nightly-test", _COMMIT)
_LICENCE_TEXT = "Apache License 2.0\n\n--- LLVM Exceptions to the Apache 2.0 License ----\n"
_LLVM_LICENCE_TEXT = "LLVM Project\n\n--- LLVM Exceptions to the Apache 2.0 License ----\n"


@dataclasses.dataclass(frozen=True)
class _ToolkitInstall:
    """A located toolkit's install root and version, as the adapter builder reads it."""

    root: Path
    version: str | None


@dataclasses.dataclass(frozen=True)
class _GpuBackendSpec:
    """One vendor's build inputs, as the adapter builder reads them."""

    vendor: str
    adapter_option: str
    adapter_definitions: typing.Callable[[_ToolkitInstall], dict[str, str]]
    adapter_target: str
    adapter_binaries: tuple[str, ...]
    adapter_patches: tuple[str, ...] = ()


class _CountedReplace:
    """Renames files like :func:`os.replace`, but raises on the call numbered *fail_on*."""

    def __init__(self, fail_on: int) -> None:
        """Count calls from one, and fail the one numbered *fail_on*."""
        self._fail_on = fail_on
        self._count = 0

    def __call__(self, source: Path, destination: Path) -> None:
        """Rename *source* to *destination*, or raise :class:`OSError` on the failing call."""
        self._count += 1
        if self._count == self._fail_on:
            raise OSError("disk full")
        os.replace(source, destination)


class _LockedPreviousCopies:
    """Deletes files like :meth:`pathlib.Path.unlink`, but refuses a ``.previous`` copy."""

    def __call__(self, path: Path) -> None:
        """Delete *path*, or raise :class:`PermissionError` for a ``.previous`` copy."""
        if path.name.endswith(".previous"):
            raise PermissionError(13, "file is in use", str(path))
        path.unlink()


class _ListHandler(logging.Handler):
    """Keeps the formatted message of every record it receives."""

    def __init__(self) -> None:
        """Start with no messages."""
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        """Keep the message of *record*."""
        self.messages.append(record.getMessage())


@dataclasses.dataclass
class _Scene:
    """What one build holds: the runner, the builder, the places it touches and its result."""

    result: bool
    runner: InMemoryBuildStepExecutor
    builder: AdapterBuilder
    toolchain_root: Path
    work_root: Path
    install: _ToolkitInstall


def _fake_spec(binary_bases: tuple[str, ...] = ("ur_adapter_fake",),
               patches: tuple[str, ...] = ()) -> _GpuBackendSpec:
    """Return one backend spec whose fields exercise the adapter builder's plumbing."""
    return _GpuBackendSpec(
        vendor="fake",
        adapter_option="UR_BUILD_ADAPTER_FAKE",
        adapter_definitions=lambda install: {"FAKE_ROOT": str(install.root)},
        adapter_target="ur_adapter_fake",
        adapter_binaries=binary_bases,
        adapter_patches=patches,
    )


@pytest.fixture
def short_work_root():
    """Return a build root short enough to pass the Windows long-path guard, or skip."""
    root = Path(tempfile.mkdtemp(prefix="ur"))
    if len(str(root)) > 60:
        shutil.rmtree(root, ignore_errors=True)
        pytest.skip(f"TEMP path too long for the adapter build guard: {root}")
    yield root
    shutil.rmtree(root, ignore_errors=True)


def _windows_cfg(**overrides) -> ProvisionSettings:
    """Return a Windows configuration with a plain cmake command name."""
    return ProvisionSettings(platform="windows", cmake_exe="cmake", **overrides)


def _linux_cfg(**overrides) -> ProvisionSettings:
    """Return a Linux configuration with a plain cmake command name."""
    return ProvisionSettings(platform="linux", cmake_exe="cmake", **overrides)


def _produce(work_root: Path, names: list[str], folder: str = "bin") -> None:
    """Write the files a successful cmake build leaves in *folder* of the build of :data:`_COMMIT`."""
    output_dir = work_root / f"fake-{_COMMIT[:8]}" / folder
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        (output_dir / name).write_bytes(b"fake")
    _plant_licences(work_root)


def _plant_licences(work_root: Path, text: str = _LICENCE_TEXT) -> None:
    """Write the LICENSE.TXT the fetched Unified Memory Framework source tree holds."""
    framework = work_root / f"d-{_COMMIT[:8]}" / "unified-memory-framework-src"
    framework.mkdir(parents=True, exist_ok=True)
    (framework / "LICENSE.TXT").write_text(text, encoding="utf-8")


def _plant_runtime_licence(source_dir: Path) -> None:
    """Write the LICENSE.TXT a checkout of the unified-runtime folder holds."""
    folder = source_dir / "unified-runtime"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "LICENSE.TXT").write_text(_LICENCE_TEXT, encoding="utf-8")


def _plant_llvm_licence(source_dir: Path) -> None:
    """Write the llvm/LICENSE.TXT a checkout whose sparse set names it holds."""
    folder = source_dir / "llvm"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "LICENSE.TXT").write_text(_LLVM_LICENCE_TEXT, encoding="utf-8")


def _plant_checkout(source_dir: Path) -> None:
    """Write both licence texts a complete sparse checkout of intel/llvm holds."""
    _plant_runtime_licence(source_dir)
    _plant_llvm_licence(source_dir)


class _CheckoutRunner:
    """Runs commands through *inner* and writes the files a passing git step would bring."""

    def __init__(self, inner: InMemoryBuildStepExecutor) -> None:
        """Wrap *inner*, whose recorded calls stay the ones the tests read."""
        self._inner = inner

    def run(self, argv: list[str], cwd: Path | None, env: dict[str, str] | None) -> int:
        """Run *argv* and plant the LLVM text on a sparse set, both texts on a checkout."""
        code = self._inner.run(argv, cwd, env)
        if code == 0 and argv[:3] == ["git", "sparse-checkout", "set"] and cwd is not None:
            _plant_llvm_licence(cwd)
        if code == 0 and argv[:2] == ["git", "checkout"] and cwd is not None:
            _plant_checkout(cwd)
        return code


def _builder(tmp_path: Path, work_root: Path, *, console, cfg: ProvisionSettings | None = None,
             runner: InMemoryBuildStepExecutor | None = None, **seams) -> _Scene:
    """Return a scene that holds a builder over *runner* and a fresh toolchain folder, not yet run."""
    toolchain_root = tmp_path / "llvm-sycl"
    toolchain_root.mkdir(exist_ok=True)
    chosen = runner or InMemoryBuildStepExecutor()
    seams.setdefault("git", InMemoryGitClient(default_head=_COMMIT))
    seams.setdefault("pin", _PIN)
    builder = AdapterBuilder(cfg=cfg or _windows_cfg(), runner=_CheckoutRunner(chosen), console=console,
                             work_root=work_root,
                             environment=lambda cfg: {}, **seams)
    install = _ToolkitInstall(root=tmp_path / "toolkit", version="1.0")
    return _Scene(False, chosen, builder, toolchain_root, work_root, install)


def _run(scene: _Scene, spec: _GpuBackendSpec | None = None, *, dry_run: bool = False,
         commit: str = _COMMIT) -> _Scene:
    """Build once in *scene* at *commit* and record the result in it."""
    scene.result = scene.builder.build(spec or _fake_spec(), scene.install, scene.toolchain_root,
                                       commit, dry_run=dry_run)
    return scene


def _configure_call(scene: _Scene) -> list[str]:
    """Return the cmake configure command the scene's runner recorded."""
    return next(c for c in scene.runner.calls if "-S" in c)


@pytest.mark.medium
def test_a_build_fetches_the_sources_with_a_sparse_checkout_of_the_commit(
        tmp_path, short_work_root, recording_console):
    """Check that a build fetches unified-runtime and LLVM's licence at the commit, in five steps."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    fetch_calls = [c for c in scene.runner.calls if c[0] == "git"]
    assert fetch_calls == [
        ["git", "init"],
        ["git", "remote", "add", "origin", "https://github.com/intel/llvm.git"],
        ["git", "sparse-checkout", "set", "--no-cone", "/unified-runtime/", "/llvm/LICENSE.TXT"],
        ["git", "fetch", "--depth", "1", "--filter=blob:none", "origin", _COMMIT],
        ["git", "checkout", "FETCH_HEAD"],
    ]


@pytest.mark.medium
def test_a_build_configures_the_adapter_option_and_the_toolkit_definitions(
        tmp_path, short_work_root, recording_console):
    """Check that the configure command enables the adapter and passes the vendor definitions."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    configure_call = _configure_call(scene)
    assert "-DUR_BUILD_ADAPTER_FAKE=ON" in configure_call
    assert "-DFAKE_ROOT=" + str(scene.install.root) in configure_call
    assert "-DUR_BUILD_TESTS=OFF" in configure_call
    assert any(a.startswith("-DFETCHCONTENT_BASE_DIR=") and _COMMIT[:8] in a
               for a in configure_call)


@pytest.mark.medium
def test_a_windows_configure_compiles_with_the_toolchains_clang_cl_and_lld_link(
        tmp_path, short_work_root, recording_console):
    """Check that a Windows configure names the toolchain's clang-cl and lld-link, not cl."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    bin_dir = scene.toolchain_root / "bin"
    configure_call = _configure_call(scene)
    assert f"-DCMAKE_C_COMPILER={bin_dir / 'clang-cl.exe'}" in configure_call
    assert f"-DCMAKE_CXX_COMPILER={bin_dir / 'clang-cl.exe'}" in configure_call
    assert f"-DCMAKE_LINKER={bin_dir / 'lld-link.exe'}" in configure_call
    assert "-DCMAKE_C_COMPILER=cl" not in configure_call


@pytest.mark.medium
def test_a_build_runs_cmake_on_the_adapter_target(tmp_path, short_work_root, recording_console):
    """Check that the build step names the vendor's adapter target."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    build_call = next(c for c in scene.runner.calls if c[:2] == ["cmake", "--build"])
    assert build_call[build_call.index("--target") + 1] == "ur_adapter_fake"


@pytest.mark.medium
def test_a_full_build_installs_the_binaries_into_the_toolchain(
        tmp_path, short_work_root, recording_console):
    """Check that a full build returns True and places the DLL under the toolchain's bin."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    assert scene.result is True
    assert (scene.toolchain_root / "bin" / "ur_adapter_fake.dll").is_file()


@pytest.mark.medium
def test_a_full_build_stamps_the_commit_for_the_vendor(
        tmp_path, short_work_root, recording_console):
    """Check that a full build records the built commit under the vendor in the stamp."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    stamp = json.loads((scene.toolchain_root / TOOLCHAIN_STAMP).read_text())
    assert stamp["adapters"]["fake"] == _COMMIT


@pytest.mark.medium
def test_a_second_call_with_the_same_commit_is_skipped(
        tmp_path, short_work_root, recording_console):
    """Check that a second call with the same commit runs no command."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))
    scene.runner.calls.clear()

    again = _run(scene)

    assert again.result is True
    assert again.runner.calls == []


@pytest.mark.medium
def test_a_matching_stamp_with_a_missing_binary_rebuilds(
        tmp_path, short_work_root, recording_console):
    """Check that a stamp for the commit does not skip the build when a binary is gone."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))
    (scene.toolchain_root / "bin" / "ur_adapter_fake.dll").unlink()
    scene.runner.calls.clear()

    again = _run(scene)

    assert again.result is True
    assert again.runner.calls != []
    assert (scene.toolchain_root / "bin" / "ur_adapter_fake.dll").is_file()


@pytest.mark.medium
def test_a_dry_run_runs_no_commands_and_writes_no_stamp(
        tmp_path, short_work_root, recording_console):
    """Check that a dry run returns True, runs nothing and leaves no stamp."""
    scene = _run(_builder(tmp_path, short_work_root, console=recording_console), dry_run=True)

    assert scene.result is True
    assert scene.runner.calls == []
    assert not (scene.toolchain_root / TOOLCHAIN_STAMP).exists()


@pytest.mark.medium
def test_a_dry_run_says_which_adapter_it_would_build(
        tmp_path, short_work_root, recording_console):
    """Check that a dry run prints one line naming the vendor and the short commit."""
    _run(_builder(tmp_path, short_work_root, console=recording_console), dry_run=True)

    assert recording_console.texts("info") == [
        f"(dry-run) would build fake adapter at {_COMMIT[:12]}"]


@pytest.mark.medium
def test_a_failing_configure_returns_false_and_leaves_bin_untouched(
        tmp_path, short_work_root, recording_console):
    """Check that a failing configure returns False, installs nothing and writes no stamp."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    runner = InMemoryBuildStepExecutor(fail_on="-S")

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console, runner=runner))

    assert scene.result is False
    assert not (scene.toolchain_root / "bin").exists()
    assert not (scene.toolchain_root / TOOLCHAIN_STAMP).exists()


@pytest.mark.medium
def test_a_missing_git_or_cmake_returns_false_without_raising(
        tmp_path, short_work_root, recording_console):
    """Check that an executable that is on no PATH fails the build instead of raising."""
    runner = InMemoryBuildStepExecutor(missing=True)

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console, runner=runner))

    assert scene.result is False
    assert not (scene.toolchain_root / "bin").exists()


@pytest.mark.medium
def test_a_failing_install_rolls_back_every_binary_already_placed(
        tmp_path, short_work_root, recording_console):
    """Check that a rename that fails after one binary landed leaves bin without either binary."""
    _produce(short_work_root, ["ur_adapter_fake.dll", "umf.dll"])
    scene = _builder(tmp_path, short_work_root, console=recording_console,
                     replace=_CountedReplace(fail_on=2))

    _run(scene, _fake_spec(binary_bases=("ur_adapter_fake", "umf")))

    assert scene.result is False
    assert list((scene.toolchain_root / "bin").glob("*.dll")) == []
    assert not (scene.toolchain_root / TOOLCHAIN_STAMP).exists()


@pytest.mark.medium
def test_a_failing_install_restores_a_pre_existing_binary(
        tmp_path, short_work_root, recording_console):
    """Check that a failing install puts the old binary back and removes the new one."""
    _produce(short_work_root, ["ur_adapter_fake.dll", "umf.dll"])
    scene = _builder(tmp_path, short_work_root, console=recording_console,
                     replace=_CountedReplace(fail_on=3))
    bin_dir = scene.toolchain_root / "bin"
    bin_dir.mkdir()
    (bin_dir / "ur_adapter_fake.dll").write_bytes(b"old")

    _run(scene, _fake_spec(binary_bases=("ur_adapter_fake", "umf")))

    assert scene.result is False
    assert (bin_dir / "ur_adapter_fake.dll").read_bytes() == b"old"
    assert not (bin_dir / "umf.dll").exists()


@pytest.mark.medium
@pytest.mark.parametrize(("cfg", "built", "folder", "other"), [
    (_windows_cfg(), "ur_adapter_fake.dll", "bin", "lib"),
    (_linux_cfg(), "libur_adapter_fake.so.0", "lib", "bin"),
], ids=["windows-dll", "linux-versioned-so"])
def test_a_base_name_maps_to_the_platforms_file_and_folder(
        tmp_path, short_work_root, recording_console, cfg, built, folder, other):
    """Check that the platform picks the file name and the folder it is built in and lands in."""
    _produce(short_work_root, [built], folder)

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console, cfg=cfg))

    assert scene.result is True
    assert (scene.toolchain_root / folder / built).is_file()
    assert not (scene.toolchain_root / other).exists()


@pytest.mark.medium
def test_linux_configure_does_not_force_the_msvc_compiler(
        tmp_path, short_work_root, recording_console):
    """Check that a Linux configure names no cl compiler."""
    _produce(short_work_root, ["libur_adapter_fake.so.0"], "lib")

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console, cfg=_linux_cfg()))

    configure_call = _configure_call(scene)
    assert "-DCMAKE_C_COMPILER=cl" not in configure_call
    assert "-DCMAKE_CXX_COMPILER=cl" not in configure_call


@pytest.mark.medium
@pytest.mark.parametrize(("ninja_exe", "expected"), [
    ("ninja.exe", ["-DCMAKE_MAKE_PROGRAM=ninja.exe"]),
    ("", []),
], ids=["configured", "not-configured"])
def test_configure_passes_the_configured_ninja_program_only(
        tmp_path, short_work_root, recording_console, ninja_exe, expected):
    """Check that the make program is passed when ninja is configured and omitted when not."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console,
                          cfg=_windows_cfg(ninja_exe=ninja_exe)))

    passed = [a for a in _configure_call(scene) if a.startswith("-DCMAKE_MAKE_PROGRAM=")]
    assert passed == expected


@pytest.mark.medium
def test_the_environment_provider_is_called_at_most_once_per_builder(
        tmp_path, short_work_root, recording_console):
    """Check that two builds on one builder ask for the environment once."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    asked: list[object] = []
    scene = _builder(tmp_path, short_work_root, console=recording_console)
    scene.builder.environment = lambda cfg: asked.append(cfg) or {}
    _run(scene)
    other = tmp_path / "llvm-sycl-2"
    other.mkdir()
    scene.toolchain_root = other

    _run(scene)

    assert len(asked) == 1


@pytest.mark.medium
def test_a_long_work_root_is_refused_on_windows(tmp_path, recording_console):
    """Check that a work root over the limit fails the build before any command runs."""
    scene = _run(_builder(tmp_path, tmp_path / ("x" * 80), console=recording_console))

    assert scene.result is False
    assert scene.runner.calls == []


@pytest.mark.small
def test_the_default_work_root_is_ur_under_the_dependency_root(recording_console):
    """Check that build trees go under ``ur`` in the root the dependency root is bound to."""
    root = Path("dependency-root")
    DEFAULT_HOME.bind(lambda: root)
    try:
        builder = AdapterBuilder(cfg=_linux_cfg(), runner=InMemoryBuildStepExecutor(),
                                 console=recording_console)
    finally:
        DEFAULT_HOME.bind(None)

    assert builder.work_root == root.resolve() / "ur"


@pytest.mark.medium
def test_a_previous_binary_that_cannot_be_removed_is_recorded(
        tmp_path, short_work_root, recording_console):
    """Check that a leftover ``.previous`` copy is logged and the install still succeeds."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    handler = _ListHandler()
    logger = logging.Logger("adapter-builder-test")
    logger.addHandler(handler)
    scene = _builder(tmp_path, short_work_root, console=recording_console,
                     unlink=_LockedPreviousCopies(), log=logger)
    bin_dir = scene.toolchain_root / "bin"
    bin_dir.mkdir()
    (bin_dir / "ur_adapter_fake.dll").write_bytes(b"old")

    _run(scene)

    assert scene.result is True
    assert (bin_dir / "ur_adapter_fake.dll").read_bytes() == b"fake"
    assert len(handler.messages) == 1
    assert "ur_adapter_fake.dll.previous" in handler.messages[0]


def _patched_scene(tmp_path: Path, work_root: Path, console, runner: InMemoryBuildStepExecutor,
                   body: bytes = b"patch body one") -> _Scene:
    """Return a scene whose patches folder holds ``fix.patch`` with *body*."""
    patches = tmp_path / "patches"
    patches.mkdir(exist_ok=True)
    (patches / "fix.patch").write_bytes(body)
    return _builder(tmp_path, work_root, console=console, runner=runner,
                    patches_dir=patches)


def _patched_spec() -> _GpuBackendSpec:
    """Return a backend spec that names ``fix.patch``."""
    return _fake_spec(patches=("fix.patch",))


@pytest.mark.medium
def test_a_named_patch_is_applied_after_the_fetch_and_before_the_configure(
        tmp_path, short_work_root, recording_console):
    """Check that git apply runs once, between the checkout and the configure."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    runner = InMemoryBuildStepExecutor(fail_on="--reverse")

    scene = _run(_patched_scene(tmp_path, short_work_root, recording_console, runner),
                 _patched_spec())

    calls = scene.runner.calls
    applied = [i for i, c in enumerate(calls) if c[:2] == ["git", "apply"] and "--reverse" not in c]
    assert scene.result is True
    assert len(applied) == 1
    assert calls[applied[0]][-1] == str(tmp_path / "patches" / "fix.patch")
    assert calls.index(["git", "checkout", "FETCH_HEAD"]) < applied[0] < calls.index(
        _configure_call(scene))


@pytest.mark.medium
def test_a_reused_source_that_holds_the_patch_is_not_patched_again(
        tmp_path, short_work_root, recording_console):
    """Check that a passing reverse check skips the apply on a reused source directory."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    _plant_checkout(short_work_root / f"s-{_COMMIT[:8]}")

    scene = _run(_patched_scene(tmp_path, short_work_root, recording_console,
                                InMemoryBuildStepExecutor()),
                 _patched_spec())

    applies = [c for c in scene.runner.calls if c[:2] == ["git", "apply"]]
    assert scene.result is True
    assert [c[2] for c in applies] == ["--reverse"]


@pytest.mark.medium
def test_a_failing_patch_returns_false_before_the_configure(
        tmp_path, short_work_root, recording_console):
    """Check that a patch that does not apply stops the build with a warning."""
    runner = InMemoryBuildStepExecutor(fail_on=str(tmp_path / "patches" / "fix.patch"))

    scene = _run(_patched_scene(tmp_path, short_work_root, recording_console, runner),
                 _patched_spec())

    assert scene.result is False
    assert not any("-S" in c for c in scene.runner.calls)
    assert not (scene.toolchain_root / TOOLCHAIN_STAMP).exists()


@pytest.mark.medium
def test_the_stamp_key_carries_a_digest_of_the_patch_contents(
        tmp_path, short_work_root, recording_console):
    """Check that the stamp holds the commit plus a 12 character digest of the patch."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    runner = InMemoryBuildStepExecutor(fail_on="--reverse")

    scene = _run(_patched_scene(tmp_path, short_work_root, recording_console, runner),
                 _patched_spec())

    stamp = json.loads((scene.toolchain_root / TOOLCHAIN_STAMP).read_text())
    digest = hashlib.sha256(b"patch body one").hexdigest()[:12]
    assert stamp["adapters"]["fake"] == f"{_COMMIT}+p{digest}"


@pytest.mark.medium
def test_a_bare_commit_stamp_is_rebuilt_once_the_spec_names_a_patch(
        tmp_path, short_work_root, recording_console):
    """Check that a toolchain stamped with the bare commit is not skipped for a patched spec."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    first = _run(_builder(tmp_path, short_work_root, console=recording_console))
    runner = InMemoryBuildStepExecutor(fail_on="--reverse")
    patched = _patched_scene(tmp_path, short_work_root, recording_console, runner)
    patched.toolchain_root = first.toolchain_root
    patched.builder.cfg = first.builder.cfg

    again = _run(patched, _patched_spec())

    assert again.result is True
    assert any(c[:2] == ["cmake", "--build"] for c in again.runner.calls)


@pytest.mark.medium
def test_a_stamp_with_the_patch_digest_skips_the_rebuild(
        tmp_path, short_work_root, recording_console):
    """Check that a second call with an unchanged patch runs no command."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    scene = _run(_patched_scene(tmp_path, short_work_root, recording_console,
                                InMemoryBuildStepExecutor(fail_on="--reverse")), _patched_spec())
    scene.runner.calls.clear()

    again = _run(scene, _patched_spec())

    assert again.result is True
    assert again.runner.calls == []


@pytest.mark.medium
def test_every_patch_the_cuda_spec_names_ships_with_the_package():
    """Check that the CUDA spec names the event-anchor patch and the package holds the file."""
    from sushicore.provision.gpu.adapter_builder import default_patches_dir
    from sushicore.provision.gpu.cuda import cuda_spec

    names = cuda_spec().adapter_patches

    assert names == ("cuda-event-anchor.patch",)
    assert all((default_patches_dir() / name).is_file() for name in names)



@pytest.mark.medium
def test_a_build_at_the_pinned_commit_confirms_the_head_of_the_sources(
        tmp_path, short_work_root, recording_console):
    """Check that a build whose sources end at the pinned commit builds and reports no error."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console,
                          git=InMemoryGitClient(default_head=_COMMIT)))

    assert scene.result is True
    assert recording_console.texts("error") == []


@pytest.mark.medium
def test_a_compiler_commit_other_than_the_pin_stops_before_any_fetch(
        tmp_path, short_work_root, recording_console):
    """Check that a commit the manifest does not pin fails the build with one error and runs no git."""
    scene = _run(_builder(tmp_path, short_work_root, console=recording_console),
                 commit=_OTHER_COMMIT)

    assert scene.result is False
    assert scene.runner.calls == []
    [message] = recording_console.texts("error")
    assert _OTHER_COMMIT in message
    assert _COMMIT in message


@pytest.mark.medium
def test_sources_that_end_at_another_commit_fail_the_build_and_are_removed(
        tmp_path, short_work_root, recording_console):
    """Check that a fetch landing off the pin fails with one error, builds nothing and keeps no sources."""
    git = InMemoryGitClient(default_head=_OTHER_COMMIT)

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console, git=git))

    assert scene.result is False
    assert not [c for c in scene.runner.calls if c[0] == "cmake"]
    assert not (short_work_root / f"s-{_COMMIT[:8]}").exists()
    [message] = recording_console.texts("error")
    assert _OTHER_COMMIT in message


@pytest.mark.small
def test_the_default_pin_is_the_commit_the_base_fragment_pins(recording_console):
    """Check that a builder given no pin reads the unified-runtime commit from the base fragment."""
    builder = AdapterBuilder(cfg=_linux_cfg(), runner=InMemoryBuildStepExecutor(),
                             console=recording_console, git=InMemoryGitClient())

    assert (builder.pin.name, len(builder.pin.commit)) == ("unified-runtime", 40)


@pytest.mark.medium
def test_a_full_build_installs_the_runtime_and_framework_licence_texts(
        tmp_path, short_work_root, recording_console):
    """Check that both components' LICENSE.TXT land under share/licenses/llvm-sycl with their text."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    licences = scene.toolchain_root / "share" / "licenses" / "llvm-sycl"
    assert scene.result is True
    assert (licences / "unified-runtime" / "LICENSE.TXT").read_text(encoding="utf-8") == _LICENCE_TEXT
    assert (licences / "unified-memory-framework" / "LICENSE.TXT").read_text(
        encoding="utf-8") == _LICENCE_TEXT


@pytest.mark.medium
def test_a_missing_framework_licence_fails_the_build_before_any_binary_is_installed(
        tmp_path, short_work_root, recording_console):
    """Check that a source tree without its LICENSE.TXT installs no binary, no stamp and no text."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    (short_work_root / f"d-{_COMMIT[:8]}" / "unified-memory-framework-src" / "LICENSE.TXT").unlink()

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    assert scene.result is False
    assert not (scene.toolchain_root / "bin").exists()
    assert not (scene.toolchain_root / TOOLCHAIN_STAMP).exists()
    assert any("unified-memory-framework" in text for text in recording_console.texts("warn"))


@pytest.mark.medium
def test_an_empty_licence_file_is_never_installed(tmp_path, short_work_root, recording_console):
    """Check that an empty LICENSE.TXT fails the build instead of shipping an empty text."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    _plant_licences(short_work_root, text="")

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    assert scene.result is False
    assert not (scene.toolchain_root / "share" / "licenses" / "llvm-sycl"
                / "unified-memory-framework").exists()
    assert not (scene.toolchain_root / "bin").exists()


@pytest.mark.medium
def test_a_stamped_build_without_licence_texts_is_built_again(
        tmp_path, short_work_root, recording_console):
    """Check that an adapter built before the texts were installed is not skipped as up to date."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))
    shutil.rmtree(scene.toolchain_root / "share")
    calls_before = len(scene.runner.calls)

    scene.builder.build(_fake_spec(), scene.install, scene.toolchain_root, _COMMIT, dry_run=False)

    assert len(scene.runner.calls) > calls_before
    assert (scene.toolchain_root / "share" / "licenses" / "llvm-sycl" / "unified-runtime"
            / "LICENSE.TXT").is_file()


@pytest.mark.medium
def test_a_full_build_installs_the_llvm_licence_text_from_the_checkout(
        tmp_path, short_work_root, recording_console):
    """Check that the checkout's llvm/LICENSE.TXT lands as the llvm component's text."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    installed = scene.toolchain_root / "share" / "licenses" / "llvm-sycl" / "llvm" / "LICENSE.TXT"
    assert scene.result is True
    assert installed.read_text(encoding="utf-8") == _LLVM_LICENCE_TEXT


@pytest.mark.medium
def test_a_stamped_build_lacking_only_the_llvm_licence_text_is_built_again(
        tmp_path, short_work_root, recording_console):
    """Check that an install whose only missing text is LLVM's is rebuilt and receives it."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))
    llvm_text = scene.toolchain_root / "share" / "licenses" / "llvm-sycl" / "llvm" / "LICENSE.TXT"
    llvm_text.unlink()
    scene.runner.calls.clear()

    again = _run(scene)

    assert again.result is True
    assert any(c[:2] == ["cmake", "--build"] for c in again.runner.calls)
    assert llvm_text.read_text(encoding="utf-8") == _LLVM_LICENCE_TEXT


@pytest.mark.medium
def test_a_stamped_build_with_all_three_licence_texts_is_not_built_again(
        tmp_path, short_work_root, recording_console):
    """Check that an install holding the llvm, runtime and framework texts runs no command."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))
    licences = scene.toolchain_root / "share" / "licenses" / "llvm-sycl"
    held = sorted(p.parent.name for p in licences.glob("*/LICENSE.TXT"))
    scene.runner.calls.clear()

    again = _run(scene)

    assert held == ["llvm", "unified-memory-framework", "unified-runtime"]
    assert again.result is True
    assert again.runner.calls == []


@pytest.mark.medium
def test_a_reused_checkout_without_the_llvm_licence_text_widens_its_sparse_set(
        tmp_path, short_work_root, recording_console):
    """Check that a checkout without the LLVM path gets it in one git step, not a new fetch."""
    _produce(short_work_root, ["ur_adapter_fake.dll"])
    _plant_runtime_licence(short_work_root / f"s-{_COMMIT[:8]}")

    scene = _run(_builder(tmp_path, short_work_root, console=recording_console))

    git_calls = [c for c in scene.runner.calls if c[0] == "git"]
    installed = scene.toolchain_root / "share" / "licenses" / "llvm-sycl" / "llvm" / "LICENSE.TXT"
    assert scene.result is True
    assert git_calls == [
        ["git", "sparse-checkout", "set", "--no-cone", "/unified-runtime/", "/llvm/LICENSE.TXT"]]
    assert installed.read_text(encoding="utf-8") == _LLVM_LICENCE_TEXT
