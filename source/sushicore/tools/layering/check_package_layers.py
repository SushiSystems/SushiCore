# check_package_layers.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks the shape of SushiCore's packages: layered imports, forbidden imports and ui components.

Usage: python -m sushicore.tools.layering.check_package_layers [repository root] [--report] [--rule NAME]
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.checking.ignored_paths import walk_files  # noqa: E402

K_SOURCE = Path("source")


@dataclass(frozen=True, slots=True)
class LayeredPackage:
    """Holds one package's layer table and what its modules may not import.

    `strict` forbids an import within one layer; `nested` reads imports inside functions too;
    each name in `grouped` is a sub-package whose modules share its one layer.
    """

    name: str
    layers: dict[str, int]
    strict: bool
    nested: bool
    grouped: frozenset[str] = frozenset()
    forbidden: frozenset[str] = frozenset()


K_LAYERED = (
    LayeredPackage(
        name="sushicore.backlog",
        layers={
            "errors": 0, "model": 1, "store": 2, "order": 2,
            "check": 3, "renumber": 3, "editor": 3, "git_runner": 0, "owner_dialog": 2,
            "admission": 3, "history": 4, "flow": 5, "triage": 5, "migrate": 3,
            "command_context": 6, "command_read": 7, "command_write": 7, "commands": 8, "__main__": 9,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.devices",
        layers={
            "errors": 0, "device_kind": 0, "device_level": 0, "target_architecture": 0,
            "machine_device": 1, "device_setting": 1, "maker_toolkit": 0, "device_toolkits": 1,
            "device_toolkits_memory": 1, "device_source": 2, "device_source_memory": 2, "device_name": 2,
            "device_choice": 2, "device_selection": 2, "choice_text": 3, "selection_rule": 3,
            "kernel_targets": 3,
            "choice_store": 4, "choice_store_memory": 4, "automatic_rule": 4, "named_rule": 4,
            "every_device_rule": 4, "chosen_rule": 5, "selection_reader": 6, "choice_editor": 6,
            "device_board": 7,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.design",
        layers={
            "errors": 0, "model": 1, "store": 2, "check": 3, "merge": 3, "commands": 4, "__main__": 5,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.docs_bundle",
        layers={
            "errors": 0, "markdown_scan": 0,
            "page_text": 1, "publish_list": 1, "api_reference": 1, "bundle_archive": 1,
            "source_revision": 1,
            "page_order": 2, "page_set": 3, "bundle_manifest": 4, "producer": 5,
            "commands": 6, "__main__": 6,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.hardware_report",
        layers={
            "errors": 0, "record.model": 0, "record.characteristic_names": 0, "record": 0,
            "record.json_fields": 1, "record.row_codec": 2, "record.result_stream": 3,
            "record.report_file": 3,
            "collect": 0, "collect.exit_codes": 1, "collect.run_limits": 1,
            "collect.program_launcher": 2,
            "collect.redactor": 1, "collect.windows_machine": 1, "collect.linux_machine": 1,
            "collect.machine_probe": 2, "collect.suite": 2, "collect.collector": 4,
            "collect.session": 5, "collect.kit_main": 6,
            "analyse": 0, "analyse.kernel_name": 1, "analyse.percentage": 1,
            "analyse.ceilings": 1, "analyse.row_analysis": 2, "analyse.fleet": 3,
            "analyse.finding": 4, "analyse.diagnosis": 6,
            "analyse.rules": 0, "analyse.rules.above_ceiling": 5, "analyse.rules.battery_power": 5,
            "analyse.rules.behind_peers": 5, "analyse.rules.below_ceiling": 5,
            "analyse.rules.dead_program": 5, "analyse.rules.drift": 5,
            "analyse.rules.fault_at_exit": 5, "analyse.rules.host_overhead": 5,
            "analyse.rules.lost_measurement": 5, "analyse.rules.many_launches": 5,
            "analyse.rules.size_cliff": 5, "analyse.rules.slow_device": 5,
            "analyse.rules.unmeasured_adapter": 5, "analyse.rules.unstable_timing": 5,
            "analyse.csv_export": 5, "analyse.terminal_summary": 5, "analyse.report_page": 5,
            "kit": 0, "kit.portable_executable": 1, "kit.library_finder": 2, "kit.kit_builder": 7,
            "suite_source": 3, "commands": 8, "__main__": 9,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click", "rich"}),
    ),
    LayeredPackage(
        name="sushicore.map",
        layers={
            "errors": 0, "tier_order": 0, "strong_groups": 0, "cmake_script": 0, "script_variables": 0,
            "repository_files": 0, "change_history": 0, "rules": 0, "subcommands": 0,
            "model": 1,
            "cmake_targets": 2, "include_resolver": 2, "python_packages": 2, "dependency_analysis": 2,
            "source_language": 2,
            "link_resolver": 3, "evidence": 3, "relation_text": 3, "c_language": 3,
            "python_language": 3,
            "languages": 4, "finding": 4,
            "map_builder": 5, "accepted_findings": 5,
            "problem_report": 6,
            "rules.busy_base": 6, "rules.cheap_cut": 6, "rules.header_cycle": 6,
            "rules.hidden_coupling": 6, "rules.hub_module": 6, "rules.module_cycle": 6,
            "rules.private_reach": 6, "rules.test_only_header": 6, "rules.undeclared_dependency": 6,
            "rules.unused_dependency": 6, "rules.unused_module": 6, "rules.upward_dependency": 6,
            "module_brief": 7, "map_page": 7, "problem_finder": 7,
            "map_session": 8, "map_command": 9,
            "subcommands.window": 9, "subcommands.who": 9, "subcommands.deps": 9,
            "subcommands.why": 9, "subcommands.detach": 9, "subcommands.brief": 9,
            "subcommands.problems": 9,
            "commands": 10, "__main__": 11,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.release_manifest",
        layers={
            "errors": 0, "file_digest": 0, "signing": 0,
            "install_additions": 1, "tree_digest": 1, "ed25519": 1,
            "manifest": 2, "reader": 3, "writer": 3, "verification": 4,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.testing",
        layers={"labels": 0, "size_timeouts": 1, "options": 0, "result_files": 0, "shards": 0, "gtest_filter": 0, "filter_argument": 0, "junit_report": 0, "accelerator_slots": 0, "module_tests": 1, "program_cases": 2, "job_count": 1, "shard_registrations": 1, "shard_case_run": 2, "slow_rerun": 3, "rerun": 4, "program_runner": 2, "start_check": 3, "filtered_run": 3, "budget": 4, "session": 5, "commands": 6},
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.build_purpose",
        layers={"purpose": 0, "purpose_rule": 1, "purpose_switch": 1, "runs_on_option": 2},
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.command_surface",
        layers={
            "errors": 0, "verbs": 0, "command_parameter": 0,
            "build_service": 0, "run_service": 0, "bench_service": 0, "check_service": 0,
            "panels": 1, "build_types": 1, "sanitize_option": 1, "command_function": 1,
            "verb_assertions": 1, "options": 2,
            "build_command": 3, "run_command": 3, "bench_command": 3, "check_command": 3,
            "records_commands": 3, "toolchain_service": 0, "toolchain_command": 3,
            "devices_service": 0, "devices_command": 3,
        },
        strict=True,
        nested=False,
        forbidden=frozenset({"typer", "click"}),
    ),
    LayeredPackage(
        name="sushicore.provision",
        layers={
            "default_console": 0, "dependency_home": 0, "download_checking": 0, "verifier_slot": 0, "output_memory": 0, "config": 0, "home": 0, "manifests": 0, "integrity": 0, "closure": 1, "closure_memory": 1,
            "download_verifier": 1, "selection": 5,
            "system": 1, "probe": 1, "glob_search": 0, "intel_oneapi_repo": 2, "gpu_vendor": 1, "vs_locator": 1, "toolchains.stamp": 1, "gpu.compiler_identity": 1,
            "toolchains.compiler_identity": 1,
            "fragments": 1, "registry": 1, "lock": 1, "doctor": 1, "check_state": 0, "check_result": 1, "check": 1, "function_check": 1, "doctor_report": 1,
            "pipeline": 1, "toolchain_selection": 0, "step_result": 0, "install_context": 1, "step": 1, "sinks": 2, "gpu.backend": 2, "gpu.cuda": 2, "gpu.cuda_hardware": 1,
            "gpu.cuda_redist": 1, "gpu.cuda_selection": 1, "gpu.cuda_toolkit_installer": 1,
            "gpu.cuda_toolkit": 2, "gpu.rocm_toolkit": 0,
            "gpu.toolkit_choice": 0, "gpu.toolkit_choice_file": 0, "gpu.gpu_hardware": 0,
            "gpu.toolkit_vendor": 0, "gpu.chosen_toolkit_locator": 2, "gpu.cuda_vendor": 2,
            "gpu.amd_hardware": 1, "gpu.rocm_package": 0, "gpu.rocm_tarball_index": 1,
            "gpu.rocm_selection": 1, "gpu.rocm_toolkit_installer": 1, "gpu.rocm_vendor": 2,
            "gpu.cuda_release": 0, "gpu.rocm": 2, "gpu.opencl_gpu": 0, "gpu.opencl_gpu_program": 0,
            "gpu.opencl_library": 0, "opencl_processor_program": 1,
            "gpu.amd_opencl_hardware": 1, "gpu.deb_archive": 0, "gpu.toolchain_part": 0,
            "gpu.machine_readings": 1, "gpu.adapter_devices": 2, "gpu.nvidia_devices": 1,
            "gpu.opencl_devices": 2, "gpu.amd_topology_devices": 2, "processor_devices": 0,
            "opencl_processors": 1, "processor_driver_layout": 2, "processor_driver_windows": 2,
            "processor_driver_linux": 2, "processor_driver": 2, "processor_driver_installer": 3,
            "processor_driver_state": 3, "processor_stage": 5, "download_stage": 2, "nvidia_tools_stage": 5,
            "download_stages": 5, "processor_check": 5,
            "machine_devices": 3, "gpu.toolkit_offer": 0, "registered_toolkits": 3, "toolchain_toolkits": 5,
            "inventory_row": 0, "device_rows": 2,
            "gpu.toolkit_environment": 2, "gpu.rocm_device_library_index": 2,
            "gpu.rocm_device_libraries": 2, "gpu.toolchain_part_memory": 0,
            "gpu.level_zero": 2, "gpu.registry": 2, "gpu.provisioning": 2, "gpu.adapter_builder": 2,
            "gpu": 2, "checks": 5, "packages": 3, "toolchains": 4, "toolchains.intel_llvm": 4,
            "toolchains.sushisycl": 4, "toolchains.sushisycl_package": 4,
            "toolchains.front_end_bundle": 4, "toolchains.nvidia_tools": 4,
            "toolchains.driver_nvidia_tools": 4, "toolchains.nvidia_tools_provider": 4,
            "toolchains.sushisycl_parts": 4,
            "toolchains.driver_settings": 0, "archive_files": 0, "nvidia_licence": 1,
            "toolchains.toolchain_search": 1, "toolchains.sycl_toolchain": 2,
            "toolchains.building": 3, "toolchains.building.llvm_bundle": 2,
            "toolchains.building.sanitizer_flags": 2, "toolchains.building.intel_llvm": 3,
            "toolchains.building.adaptive_cpp": 3, "toolchains.building.one_api": 3,
            "toolchains.building.sushi_sycl": 3, "toolchain_status": 5, "local_config": 5,
            "toolchains.adaptivecpp": 4, "toolchains.oneapi": 4, "toolchains._process": 1, "toolchains.toolchain_licence": 0,
            "install_location": 0, "toolchains.toolchain": 3, "toolchains.registry": 4,
            "gpu_machine": 0, "result_console": 0, "provision_console": 0, "doctor_console": 1, "adapter_provisioner": 3, "machine_actions": 5, "gpu_stage": 5, "package_lists": 0, "dependency_presence": 4, "detect_step": 5, "uninstall_step": 5, "configure_step": 6, "install_deps_step": 6, "licence_consent": 1, "licence_consent_memory": 2, "licence_consent_step": 2, "outcome": 0, "module_manifest": 2, "machine_seams": 3, "module_provision": 5, "link_command": 6, "module_plan": 6,
            "doctor_command": 7, "setup_command": 8, "commands": 9, "sushi_sources": 1, "head_state": 0, "head_reading": 1, "git_client": 2, "git_trust_check": 3, "process_run": 1, "source_pins": 1, "pinned_checkout": 2,
            "sushi_fetch": 5, "pin_chain": 2, "sushi_setup": 5, "module_checks": 5, "sushi_source_check": 5,
            "host": 0, "host.base": 0, "host.current": 0, "host.posix": 0, "host.windows": 0, "target": 0, "target.base": 0, "target.current": 0, "target.linux": 0, "target.windows": 0, "links": 0, "user_environment": 0, "user_environment_memory": 0, "migrate": 4, "migration_error": 0, "migration_journal": 0, "migration_disk": 1, "tree_removal": 1, "migration_plan": 2, "migration_movers": 3,
            "sushi_packages": 2, "package_install": 1, "captured_run": 0, "packed_tree": 5, "packing_command": 6, "package_command": 7, "ship_command": 7, "steps": 7, 
            "gpu.adapter_builder_compat": 1, "toolchains.adaptivecpp_compat": 3,
            "fragments_memory": 1, "pipeline_memory": 1, "sinks_memory": 0, "git_client_memory": 4, "gpu.backend_memory": 2, "gpu.adapter_builder_memory": 2,
            "gpu.toolkit_vendor_memory": 1, "gpu.cuda_selection_memory": 1, "gpu.cuda_vendor_memory": 2,
            "gpu.rocm_vendor_memory": 2,
            "target_plans": 0, "probe_plan": 0, "probe_plans": 2,
            "manager_plan": 3, "manager_plans": 4, "llvm_plan": 3, "llvm_plans": 5,
            "install_deps_plan": 5, "toolchain_install": 5, "install_deps_plans": 6,
            "uninstall_plan": 3, "uninstall_plans": 5,
        },
        strict=False,
        nested=True,
        grouped=frozenset({
            "packages", "sushi_packages", "probe_plans", "manager_plans", "llvm_plans",
            "install_deps_plans", "uninstall_plans",
        }),
        forbidden=frozenset({"sushihub"}),
    ),
    LayeredPackage(
        name="sushicore.tools.unlinked",
        layers={
            "model": 0, "protocols": 0, "vendored": 0,
            "git_source": 1, "matching": 1, "scanner": 1,
            "adapters": 2,
            "proof": 3,
            "check_unlinked": 4,
        },
        strict=False,
        nested=False,
        grouped=frozenset({"adapters"}),
        forbidden=frozenset({"typer", "click", "rich"}),
    ),
)
K_COMPONENTS = "sushicore.ui"
K_COMPONENT_EXEMPT = frozenset({"__init__.py", "component.py"})
K_COMPONENT_IMPORTS = frozenset({"sushicore.theme", "sushicore.brand", "sushicore.markup", "sushicore.ui.component"})
K_COMPONENT_PACKAGES = frozenset({"rich"})


@dataclass(frozen=True, slots=True)
class Source:
    """Holds one Python file of a package: its path, its path below the package folder and its tree."""

    path: Path
    relative: PurePosixPath
    tree: ast.Module


@dataclass(frozen=True, slots=True)
class Repository:
    """Holds the parsed files of each package the rules read, by dotted package name."""

    packages: Mapping[str, tuple[Source, ...]]


def collect(paths: list[Path]) -> Iterable[Repository]:
    """Returns each given folder as a repository, the files of its packages under source/ parsed."""
    return [_read(path) for path in paths if path.is_dir()]


def _read(root: Path) -> Repository:
    """Returns the files of every layered package, at any depth, and the files directly among the components."""
    packages = {}
    for name in [*(package.name for package in K_LAYERED), K_COMPONENTS]:
        folder = root / K_SOURCE / Path(*name.split("."))
        found: Iterable[Path] = []
        if folder.is_dir():
            found = sorted(folder.glob("*.py")) if name == K_COMPONENTS else \
                (path for path in walk_files(folder) if path.suffix == ".py")
        packages[name] = tuple(_source(folder, path) for path in found)
    return Repository(packages)


def _source(folder: Path, path: Path) -> Source:
    """Returns one Python file of the package in *folder*, read and parsed."""
    return Source(path, PurePosixPath(path.relative_to(folder).as_posix()),
                  ast.parse(path.read_text(encoding="utf-8")))


def _key(package: LayeredPackage, relative: PurePosixPath) -> str:
    """Returns the layer-table key of a module, "" for the package's own __init__."""
    parts = [part for part in relative.with_suffix("").parts if part != "__init__"]
    if parts and parts[0] in package.grouped:
        return parts[0]
    return ".".join(parts)


def _imported(tree: ast.Module, nested: bool) -> Iterator[ast.Import | ast.ImportFrom]:
    """Yields the import statements of a file, at module level only unless nested."""
    nodes = ast.walk(tree) if nested else iter(tree.body)
    yield from (node for node in nodes if isinstance(node, (ast.Import, ast.ImportFrom)))


def _targets(package: LayeredPackage, own_package: list[str], node: ast.AST) -> Iterator[tuple[int, str]]:
    """Yields the line and the layer-table key of each module of the package an import names.

    *own_package* holds the folders between the package and the importing file.
    """
    if isinstance(node, ast.Import):
        bases = [alias.name for alias in node.names]
        named: list[list[str]] = [[]]
    else:
        if node.level:
            base = own_package[: len(own_package) - (node.level - 1)] if node.level > 1 else own_package
            bases = [".".join([package.name, *base, *([node.module] if node.module else [])])]
        else:
            bases = [node.module or ""]
        named = [[]] + [[alias.name] for alias in node.names if alias.name != "*"]
    prefix = package.name + "."
    for base in bases:
        for extra in named:
            dotted = ".".join([base, *extra])
            if not dotted.startswith(prefix):
                continue
            parts = dotted[len(prefix):].split(".")
            key = parts[0] if parts[0] in package.grouped else ".".join(parts)
            if key in package.layers:
                yield node.lineno, key


def _unlayered_keys(package: LayeredPackage, keys: Iterable[str]) -> Iterator[str]:
    """Yields each layer-table key the package's table does not list, the package's own "" aside."""
    yield from (key for key in keys if key and key not in package.layers)


def rule_unlayered_module(repository: Repository) -> Iterator[Issue]:
    """Yields an issue for each module of a layered package that its layer table does not list."""
    for package in K_LAYERED:
        for source in repository.packages.get(package.name, ()):
            for key in _unlayered_keys(package, [_key(package, source.relative)]):
                yield Issue(source.path, 1, f"{key} has no layer in the {package.name} table")


def _upward_imports(
    package: LayeredPackage, own: str, own_package: list[str], tree: ast.Module,
) -> Iterator[tuple[int, str]]:
    """Yields the line and the target of each import of a higher layer, or the same one when strict.

    *own* is the importing module's layer-table key and *own_package* the folders between the
    package and the importing file.
    """
    for node in _imported(tree, package.nested):
        for line, target in _targets(package, own_package, node):
            upward = package.layers[target] >= package.layers[own] if package.strict \
                else package.layers[target] > package.layers[own]
            if target != own and upward:
                yield line, target


def rule_upward_import(repository: Repository) -> Iterator[Issue]:
    """Yields an issue for each import of a module in a higher layer, or the same one when strict."""
    for package in K_LAYERED:
        for source in repository.packages.get(package.name, ()):
            own = _key(package, source.relative)
            if own not in package.layers:
                continue
            own_package = list(source.relative.parts[:-1])
            for line, target in _upward_imports(package, own, own_package, source.tree):
                yield Issue(source.path, line, f"{own} imports {target}, which is not in a lower layer")


def _forbidden_names(package: LayeredPackage, tree: ast.Module) -> Iterator[tuple[int, str]]:
    """Yields the line and the name of each import the package's modules may not make."""
    for node in _imported(tree, package.nested):
        names = [alias.name for alias in node.names] if isinstance(node, ast.Import) \
            else [node.module or ""] if not node.level else []
        for name in names:
            if name.split(".")[0] in package.forbidden:
                yield node.lineno, name


def rule_forbidden_import(repository: Repository) -> Iterator[Issue]:
    """Yields an issue for each import a layered package's modules may not make."""
    for package in K_LAYERED:
        for source in repository.packages.get(package.name, ()):
            for line, name in _forbidden_names(package, source.tree):
                yield Issue(source.path, line, f"{package.name} may not import {name}")


def _pascal(stem: str) -> str:
    """Returns a file stem in Pascal case."""
    return "".join(word.capitalize() for word in stem.split("_"))


def _decorator_names(definition: ast.ClassDef) -> dict[str, ast.expr]:
    """Returns a class's decorators by their last name."""
    named = {}
    for decorator in definition.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        named[ast.unparse(target).split(".")[-1]] = decorator
    return named


def _component_problems(stem: str, tree: ast.Module) -> Iterator[tuple[int, str]]:
    """Yields the line and the problem of each way a ui file named *stem* breaks the component shape."""
    expected = _pascal(stem)
    public = [node for node in tree.body if isinstance(node, ast.ClassDef) and not node.name.startswith("_")]
    if [node.name for node in public] != [expected]:
        yield 1, f"defines {[node.name for node in public]}, not the one public class {expected}"
        return
    definition = public[0]
    decorators = _decorator_names(definition)
    if "final" not in decorators:
        yield definition.lineno, f"{expected} is not marked final"
    dataclass = decorators.get("dataclass")
    keywords = {keyword.arg: ast.unparse(keyword.value) for keyword in getattr(dataclass, "keywords", [])}
    if keywords.get("frozen") != "True" or keywords.get("slots") != "True":
        yield definition.lineno, f"{expected} is not a frozen dataclass with slots"
    render = [node for node in definition.body if isinstance(node, ast.FunctionDef) and node.name == "render"]
    if not render or [argument.arg for argument in render[0].args.args] != ["self", "theme"]:
        yield definition.lineno, f"{expected}.render does not take exactly self and theme"


def _absolute(node: ast.ImportFrom) -> str:
    """Returns the module a ui file's from-import names, a relative one resolved."""
    if not node.level:
        return node.module or ""
    package = K_COMPONENTS.split(".")
    base = package[: len(package) - (node.level - 1)]
    return ".".join([*base, *([node.module] if node.module else [])])


def _import_problems(tree: ast.Module) -> Iterator[tuple[int, str]]:
    """Yields the line and the problem of each import a ui component may not make."""
    for node in ast.walk(tree):
        names = [alias.name for alias in node.names] if isinstance(node, ast.Import) \
            else [_absolute(node)] if isinstance(node, ast.ImportFrom) else []
        for name in names:
            root = name.split(".")[0]
            if root not in sys.stdlib_module_names and root not in K_COMPONENT_PACKAGES \
                    and name not in K_COMPONENT_IMPORTS:
                yield node.lineno, f"a component may not import {name}"


def rule_ui_component(repository: Repository) -> Iterator[Issue]:
    """Yields an issue for each ui file that is not one final frozen component importing what it may."""
    for source in repository.packages.get(K_COMPONENTS, ()):
        if source.path.name in K_COMPONENT_EXEMPT:
            continue
        for line, problem in [*_component_problems(source.path.stem, source.tree), *_import_problems(source.tree)]:
            yield Issue(source.path, line, problem)


K_CHECKER = Checker(
    description="Checks SushiCore's package layers, forbidden imports and ui components.",
    collect=collect,
    rules={
        "rule_unlayered_module": rule_unlayered_module,
        "rule_upward_import": rule_upward_import,
        "rule_forbidden_import": rule_forbidden_import,
        "rule_ui_component": rule_ui_component,
    },
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
