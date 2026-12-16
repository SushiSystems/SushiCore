# test_package_resolver.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for the bottom-up resolution of a consumer's closure."""

from __future__ import annotations

import os

import pytest

from sushicore.provision.sushi_packages.build_tree import BuildTree
from sushicore.provision.sushi_packages.package_environment import K_MARKER
from sushicore.provision.sushi_packages.package_error import (
    PackageConflictError,
    PackageError,
)
from sushicore.provision.sushi_packages.package_mirror import K_DIGEST_FILE

from .package_fakes import Rig

pytestmark = pytest.mark.medium

#: A modification time long before any test run, in seconds.
K_LONG_AGO = 1_000_000_000


@pytest.fixture
def rig(tmp_path):
    """Return a workspace and a resolver over a temporary store."""
    return Rig(tmp_path)


def _digest(package_set, name):
    """Return the digest of *name* in *package_set*."""
    return package_set.get(name).package.digest


def test_the_diamond_resolves_one_runtime_package(rig):
    """AI to BLAS to Runtime and AI to Runtime give one runtime package, built once."""
    result = rig.resolver.resolve(rig.request())
    assert result.names() == ["sushilog", "sushiruntime", "sushiblas"]
    built = [request.key.name for request in rig.builder.requests]
    assert built == ["sushilog", "sushiruntime", "sushiblas"]
    blas = rig.store.find_digest("sushiblas", _digest(result, "sushiblas"))
    assert dict(blas.below())["sushiruntime"] == _digest(result, "sushiruntime")


def test_a_changed_runtime_source_gives_blas_a_new_key(rig):
    """A changed runtime source gives the runtime and the BLAS a new digest, not the log."""
    before = rig.resolver.resolve(rig.request())
    rig.edit("sushiruntime", "src/a.cpp", "// changed")
    after = rig.resolver.resolve(rig.request())
    assert _digest(after, "sushiruntime") != _digest(before, "sushiruntime")
    assert _digest(after, "sushiblas") != _digest(before, "sushiblas")
    assert _digest(after, "sushilog") == _digest(before, "sushilog")


def test_a_docs_only_difference_builds_nothing(rig):
    """A change under docs/ and in a page leaves every package as it was and builds nothing."""
    rig.resolver.resolve(rig.request())
    builds = len(rig.builder.requests)
    rig.edit("sushiruntime", "docs/guide.txt", "text")
    rig.edit("sushiruntime", "README.md", "page")
    rig.resolver.resolve(rig.request())
    assert len(rig.builder.requests) == builds


def test_a_second_run_builds_nothing(rig):
    """The second resolution builds no package."""
    rig.resolver.resolve(rig.request())
    rig.resolver.resolve(rig.request())
    assert len(rig.builder.requests) == 3


def test_a_second_run_reports_every_package_as_reused(rig):
    """The second resolution prints one reused line per library."""
    first = rig.resolver.resolve(rig.request())
    rig.resolver.resolve(rig.request())
    assert rig.lines.lines[3:] == [f"{name}: reused {_digest(first, name)[:12]}"
                                   for name in first.names()]


def test_the_first_run_reports_built_with_seconds(rig):
    """The first resolution prints one built line with the build time per library."""
    first = rig.resolver.resolve(rig.request())
    assert rig.lines.lines == [f"{name}: built {_digest(first, name)[:12]} in 2.5s"
                               for name in first.names()]


def test_another_build_type_is_another_package(rig):
    """A package of another build type is never used for this one."""
    release = rig.resolver.resolve(rig.request())
    debug = rig.resolver.resolve(rig.request(build_type="Debug"))
    assert _digest(release, "sushilog") != _digest(debug, "sushilog")


def test_the_consumer_gets_its_own_stable_link(rig):
    """The definition of the runtime names its config folder through the consumer's link."""
    definitions = rig.resolver.resolve(rig.request()).definitions()
    link = rig.root / "sushiruntime" / f"@{BuildTree('release', (), 'tc').id}-sushiai"
    config = link / "prefix" / "lib" / "cmake" / "SushiRuntime"
    assert definitions[1] == f"-DSushiRuntime_DIR={config}"


def test_a_library_without_a_cli_and_without_a_package_is_refused(tmp_path):
    """The refusal names the fragment to add the cli key to."""
    rig = Rig(tmp_path)
    (rig.workspace / "sushilog" / "cli" / "sushistack.deps.toml").write_text(
        "[module]\ndepends_on = []\n", encoding="utf-8")
    with pytest.raises(PackageError, match="sushistack.deps.toml"):
        rig.resolver.resolve(rig.request())


def test_a_failed_build_leaves_no_partial_folder(tmp_path):
    """A build that raises leaves nothing staged behind."""
    rig = Rig(tmp_path, fail=True)
    with pytest.raises(PackageError, match="build failed"):
        rig.resolver.resolve(rig.request())
    assert not list(rig.root.rglob("*.partial"))


def test_one_library_at_two_keys_is_refused_naming_both(rig):
    """A forced BLAS built against another runtime than the one chosen is a conflict."""
    first = rig.resolver.resolve(rig.request())
    old_runtime = _digest(first, "sushiruntime")
    rig.edit("sushiruntime", "src/a.cpp", "// new")
    rig.nested({K_MARKER: "1", "SUSHIBLAS_PACKAGE": str(first.get("sushiblas").package.prefix)})
    with pytest.raises(PackageConflictError) as caught:
        rig.resolver.resolve(rig.request())
    assert old_runtime[:12] in str(caught.value)
    assert "the source tree" in str(caught.value)


def test_a_forced_package_is_taken_without_building(rig):
    """With the marker the handed-down BLAS is used, and nothing is built for it."""
    first = rig.resolver.resolve(rig.request())
    builds = len(rig.builder.requests)
    rig.nested({K_MARKER: "1", "SUSHIBLAS_PACKAGE": str(first.get("sushiblas").package.prefix)})
    second = rig.resolver.resolve(rig.request())
    assert _digest(second, "sushiblas") == _digest(first, "sushiblas")
    assert second.get("sushiblas").key is None
    assert len(rig.builder.requests) == builds


def test_a_forced_package_is_named_through_the_nested_build_link(rig):
    """A handed-down package reaches the flags through a link of its own, not its digest."""
    first = rig.resolver.resolve(rig.request())
    rig.nested({K_MARKER: "1", "SUSHIBLAS_PACKAGE": str(first.get("sushiblas").package.prefix)})
    blas = rig.resolver.resolve(rig.request()).get("sushiblas")
    assert blas.link is not None
    assert blas.link.name.startswith("@") and blas.link.name.endswith("-package")
    assert blas.link != first.get("sushiblas").link
    assert (blas.link / K_DIGEST_FILE).read_text(encoding="utf-8") == blas.package.digest
    assert str(blas.config_folder()).startswith(str(blas.link))


def test_a_filter_to_one_leaf_resolves_only_that_library(rig):
    """Naming the log builds the log alone and leaves the others out."""
    result = rig.resolver.resolve(rig.request(libraries=["sushilog"]))
    assert result.names() == ["sushilog"]
    assert result.left_out == ("sushiruntime", "sushiblas")
    assert [request.key.name for request in rig.builder.requests] == ["sushilog"]
    assert len(result.definitions()) == 1


def test_a_filter_to_a_library_with_a_dependency_resolves_both_in_order(rig):
    """Naming the runtime resolves the log below it first, and leaves the BLAS out."""
    result = rig.resolver.resolve(rig.request(libraries=["sushiruntime"]))
    assert result.names() == ["sushilog", "sushiruntime"]
    assert result.left_out == ("sushiblas",)


def test_a_filter_name_outside_the_closure_is_refused(rig):
    """The refusal names the library and the closure."""
    with pytest.raises(PackageError, match="sushifoo.*sushilog, sushiruntime, sushiblas"):
        rig.resolver.resolve(rig.request(libraries=["sushifoo"]))


def test_no_filter_equals_the_whole_closure(rig):
    """None and the full list of names give the same set."""
    whole = rig.resolver.resolve(rig.request())
    named = rig.resolver.resolve(
        rig.request(libraries=["sushilog", "sushiruntime", "sushiblas"]))
    assert named.names() == whole.names()
    assert [_digest(named, n) for n in named.names()] == [_digest(whole, n) for n in whole.names()]
    assert named.left_out == ()
    assert whole.left_out == ()


def test_the_key_of_a_library_is_the_same_with_and_without_the_filter(rig):
    """A filtered resolution picks the package the whole one built."""
    whole = rig.resolver.resolve(rig.request())
    filtered = rig.resolver.resolve(rig.request(libraries=["sushiruntime"]))
    names = filtered.names()
    assert [_digest(filtered, n) for n in names] == [_digest(whole, n) for n in names]
    assert [filtered.get(n).key for n in names] == [whole.get(n).key for n in names]
    assert len(rig.builder.requests) == 3


def test_a_new_digest_keeps_the_times_of_the_consumer_files_it_did_not_change(rig):
    """A move to a new digest leaves the consumer's copy of an unchanged file at its old time."""
    original = rig.builder.build

    def build_with_headers(request):
        """Install the recorded files, then two headers: one fixed, one that follows the source."""
        original(request)
        include = request.prefix / "include"
        include.mkdir()
        (include / "same.hpp").write_text("same", encoding="utf-8")
        source = (request.checkout / "src" / "a.cpp").read_text(encoding="utf-8")
        (include / "changing.hpp").write_text(source, encoding="utf-8")

    rig.builder.build = build_with_headers
    first = rig.resolver.resolve(rig.request()).get("sushiruntime")
    for path in first.link.rglob("*"):
        if path.is_file():
            os.utime(path, (K_LONG_AGO, K_LONG_AGO))
    rig.edit("sushiruntime", "src/a.cpp", "// changed")
    second = rig.resolver.resolve(rig.request()).get("sushiruntime")
    assert second.package.digest != first.package.digest
    include = second.link / "prefix" / "include"
    assert (include / "same.hpp").stat().st_mtime == K_LONG_AGO
    assert (include / "changing.hpp").stat().st_mtime > K_LONG_AGO


def test_c_abi_own_toolchain_skips_private_cpp_deps_and_reuses_across_compilers(tmp_path):
    """C-ABI own-toolchain packages are reused across cl.exe and clang++ without building private C++ deps."""
    from pathlib import Path
    from sushicore.provision.sushi_packages.closure_walk import ClosureWalk
    from sushicore.provision.sushi_packages.configure_inputs import (
        ConfigureInputs,
        MemoryCMakeVersion,
        MemoryVcpkgHead,
    )
    from sushicore.provision.sushi_packages.forced_packages import ForcedPackages
    from sushicore.provision.sushi_packages.key_factory import KeyFactory
    from sushicore.provision.sushi_packages.lines_memory import RecordedLines
    from sushicore.provision.sushi_packages.link_publisher import LinkPublisher
    from sushicore.provision.sushi_packages.monotonic_clock_memory import ManualMonotonicClock
    from sushicore.provision.sushi_packages.package_builder import RecordingBuilder
    from sushicore.provision.sushi_packages.package_locks import MemoryLocks, PackageLocks
    from sushicore.provision.sushi_packages.package_mirror import PackageMirror
    from sushicore.provision.sushi_packages.package_request import PackageRequest
    from sushicore.provision.sushi_packages.package_resolver import PackageResolver
    from sushicore.provision.sushi_packages.package_store import PackageStore
    from sushicore.provision.sushi_packages.source_locator import SushiSourceLocator
    from sushicore.provision.sushi_packages.source_state import MemoryInspector
    from sushicore.provision.sushi_packages.toolchain_identity import MemoryProbe, c_abi_identity
    from sushicore.provision.sushi_packages.wall_clock_memory import ManualWallClock
    from .package_fakes import K_TRACKED

    def write_lib(ws: Path, name: str, deps=(), *, cli: str = "x",
                  abi: str = "cpp", own_toolchain: bool = False) -> Path:
        co = ws / name
        (co / "cli").mkdir(parents=True, exist_ok=True)
        (co / "src").mkdir(exist_ok=True)
        (co / "src" / "a.cpp").write_text(f"// {name}", encoding="utf-8")
        joined = ", ".join(f'"{d}"' for d in deps)
        lines = ["[module]"]
        if cli:
            lines.append(f'cli = "{cli}"')
        lines.append(f'abi = "{abi}"')
        if own_toolchain:
            lines.append("own_toolchain = true")
        lines.append(f"depends_on = [{joined}]")
        (co / "cli" / "sushistack.deps.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return co

    ws = tmp_path / "ws"
    ws.mkdir()
    inspector = MemoryInspector({})
    for spec in (
        ("sushilog", (), "sl", "c", False),
        ("sushiruntime", ("sushilog",), "sr", "cpp", False),
        ("sushiai", ("sushilog", "sushiruntime"), "sa", "c", True),
    ):
        co = write_lib(ws, spec[0], spec[1], cli=spec[2], abi=spec[3], own_toolchain=spec[4])
        inspector.listing[co.resolve()] = list(K_TRACKED)
    consumer = write_lib(ws, "sushitrack", ("sushilog", "sushiai"), cli="")

    probe = MemoryProbe({
        "cl.exe": (0, "Microsoft C/C++"),
        "/llvm/clang++": (0, "clang version 19.0\nTarget: x86_64-pc-windows-msvc\n"),
    })
    root = tmp_path / "packages"
    store = PackageStore(root, keep=3, clock=ManualWallClock(), sleep=lambda _s: None)
    builder = RecordingBuilder({"sushilog": "SushiLog", "sushiai": "SushiAI"})
    locks = PackageLocks(root, factory=MemoryLocks())
    keys = KeyFactory(
        inspector,
        ConfigureInputs(MemoryCMakeVersion(), MemoryVcpkgHead()),
        identify=lambda c: f"cpp:{c}",
        version="1",
        identify_c_abi=lambda c: c_abi_identity(c, probe, platform_name="windows"),
    )
    resolver = PackageResolver(
        ClosureWalk(SushiSourceLocator()), keys, store, builder,
        ForcedPackages({}, store), locks, LinkPublisher(locks, PackageMirror(root)),
        RecordedLines(), ManualMonotonicClock(),
    )

    first = resolver.resolve(PackageRequest("sushitrack", consumer, "cl.exe", "Release"))
    assert first.names() == ["sushilog", "sushiai"]
    assert builder.requests[1].own_toolchain is True

    second = resolver.resolve(PackageRequest("sushitrack", consumer, "/llvm/clang++", "Release"))
    assert second.names() == ["sushilog", "sushiai"]
    assert len(builder.requests) == 2
    assert first.get("sushiai").package.digest == second.get("sushiai").package.digest
