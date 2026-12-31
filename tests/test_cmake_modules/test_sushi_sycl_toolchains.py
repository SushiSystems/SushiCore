# test_sushi_sycl_toolchains.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests of cmake/SushiSyclToolchains.cmake and the file of each toolchain.

Every kind of target is configured with every toolchain, and the calls and options are compared with
what that toolchain's compiler takes.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from sushicore import build_admission, build_gate
from sushicore.cmake_modules import K_CMAKE_MODULES
from sushicore.provision.config import K_DEFAULT_TOOLCHAIN
from sushicore.provision.toolchains.registry import DEFAULT_REGISTRY
from tests.test_cmake_modules.sycl_tree import K_COMPILERS, SyclTree, reported, said

pytestmark = pytest.mark.medium

#: Every name the file of a toolchain answers to, as SushiSyclToolchains.cmake lists them.
K_CONTRACT = """
sushi_sycl_require_toolchain()
foreach(name IN ITEMS find_compiler prepare_project per_source precompiles_kernels takes_driver_options
        names_cuda_arch links_modules options compile host link_module takes_device brings_gpu_tools
        portable_devices spell_devices publish_devices runtime)
    if(NOT COMMAND sushi_sycl_toolchain_${name})
        list(APPEND missing ${name})
    endif()
endforeach()
report(missing ${missing})
"""

#: The library of a stack that compiles SYCL first: it states its devices and loads the package.
K_DEVICES = """
add_library(devices INTERFACE)
sushi_sycl_publish_devices(spelled devices
    DEVICES cpu nvidia_gpu_sm_61 nvidia_gpu_sm_86 amd_gpu_gfx1036
    OPTIONS -Xneeded BUILD_OPTIONS --path=/toolkit PRECISE_FP32)
report(spelled ${spelled})
sushi_sycl_load_package()
"""

#: A program over a library built for one GPU, and the devices AdaptiveCpp's package then sees.
K_CONSUMER = """
set(SUSHI_SYCL_PACKAGE_DEVICES "generic;cuda:sm_61")
sushi_sycl_load_package()
get_property(seen GLOBAL PROPERTY ACPP_TARGETS_SEEN)
report(seen ${seen})
"""

#: A target of every kind, and what each was given.
K_TARGETS = """
add_executable(kernels main.cpp kernel.cpp)
sushi_sycl_target(kernels DEVICE_SOURCES kernel.cpp)
add_executable(linker main.cpp)
sushi_sycl_target(linker DEVICE_LINK)
add_executable(host main.cpp)
sushi_sycl_target(host HOST_HEADERS)
add_executable(whole main.cpp)
sushi_sycl_target(whole)
add_library(archive STATIC kernel.cpp)
sushi_sycl_target(archive DEVICE_SOURCES kernel.cpp)

get_property(calls GLOBAL PROPERTY SYCL_CALLS)
string(REPLACE ";" " " calls "${calls}")
report(calls "${calls}")
get_source_file_property(options kernel.cpp COMPILE_OPTIONS)
report(kernel.options ${options})
foreach(target IN ITEMS kernels linker host whole archive)
    foreach(property IN ITEMS COMPILE_OPTIONS LINK_OPTIONS LINK_LIBRARIES INTERFACE_LINK_OPTIONS)
        report_target(${target} ${property})
    endforeach()
endforeach()
"""

K_TRIPLES = "-fsycl-targets=spir64,nvidia_gpu_sm_61,amd_gpu_gfx1036"
K_PUBLISHED = (f"{K_TRIPLES};-Xneeded;-foffload-fp32-prec-div;-foffload-fp32-prec-sqrt;"
               "$<BUILD_INTERFACE:--path=/toolkit>")

#: What makes AMD's device code of Windows agree with the device libraries.
K_WIDE_CHARACTERS = "SHELL:-Xsycl-target-frontend=amdgcn-amd-amdhsa -fno-short-wchar"

#: What a link without -fsycl names before the SYCL library, whose DllMain lld-link would take.
K_BEFORE_SYCL = "msvcrt;" if os.name == "nt" else ""

#: What a unit with kernels compiles with for those devices.
K_KERNEL_OPTIONS = ";".join(("-fsycl", K_PUBLISHED, "SHELL:-Xarch_device -O3",
                             *((K_WIDE_CHARACTERS,) if os.name == "nt" else ())))


@pytest.fixture
def tree(tmp_path: Path, cmake_program: str) -> SyclTree:
    """Return a project in a temporary folder."""
    return SyclTree(tmp_path, cmake_program)


def test_the_build_declares_the_toolchains_of_the_command():
    """`toolchain` could otherwise select a name the configure refuses."""
    text = (K_CMAKE_MODULES / "SushiSyclToolchains.cmake").read_text(encoding="utf-8")

    declared = re.findall(r"^_sushi_sycl_declare_toolchain\((\S+)", text, re.MULTILINE)

    assert sorted(declared) == sorted(DEFAULT_REGISTRY.names())


@pytest.mark.parametrize("toolchain", K_COMPILERS)
def test_the_file_of_a_toolchain_answers_everything_the_build_asks(tree, toolchain):
    """A file that leaves an answer out would fail where it is asked for, on one toolchain."""
    assert tree.report(K_CONTRACT, toolchain) == {"missing": ""}


def test_an_unknown_toolchain_is_refused_with_the_known_ones(tree):
    """The answer to a typo is the list."""
    result = tree.configure("sushi_sycl_require_toolchain()", "clang++",
                            SUSHI_SYCL_TOOLCHAIN="dpcpp")

    assert result.returncode != 0
    assert all(name in result.stderr for name in ("dpcpp", *DEFAULT_REGISTRY.names()))


@pytest.mark.parametrize("compiler, toolchain", [
    ("clang++", "intel-llvm"), ("acpp", "adaptivecpp"), ("icpx", "oneapi"),
    ("g++", K_DEFAULT_TOOLCHAIN),
])
def test_a_configure_that_states_no_toolchain_follows_its_compiler(tree, compiler, toolchain):
    """A plain configure with one compiler needs no second option; any other compiler means the default."""
    result = tree.configure("sushi_sycl_require_toolchain()\nreport(chosen ${SUSHI_SYCL_TOOLCHAIN})",
                            compiler)

    assert reported(result) == {"chosen": toolchain}


def test_a_configure_that_states_no_toolchain_follows_its_packages(tree):
    """A clang++ fits two toolchains, and the package knows which one it is."""
    result = tree.configure(
        "set_property(GLOBAL APPEND PROPERTY SUSHI_SYCL_PACKAGES First=sushisycl)\n"
        "sushi_sycl_require_toolchain()\nreport(chosen ${SUSHI_SYCL_TOOLCHAIN})", "clang++")

    assert reported(result) == {"chosen": "sushisycl"}


def test_a_package_of_another_toolchain_stops_the_configure_with_both_names(tree):
    """A program of two SYCL runtimes fails at run time, far from its cause."""
    result = tree.configure(
        "sushi_sycl_require_toolchain()\n"
        "set_property(GLOBAL APPEND PROPERTY SUSHI_SYCL_PACKAGES First=intel-llvm)\n"
        "sushi_sycl_require_toolchain()", "clang++", SUSHI_SYCL_TOOLCHAIN="sushisycl")

    assert result.returncode != 0
    assert "The First package is built with the intel-llvm toolchain" in said(result)
    assert "SUSHI_SYCL_TOOLCHAIN=sushisycl" in said(result)


def test_a_compiler_of_another_toolchain_is_named(tree):
    """The configure fails later, inside a package, with neither of the two names."""
    result = tree.configure("sushi_sycl_require_toolchain()", "acpp",
                            SUSHI_SYCL_TOOLCHAIN="intel-llvm")

    assert "the compiler of adaptivecpp" in said(result)


def test_the_bootstrap_names_the_compiler_of_the_stated_toolchain(tree):
    """project() would otherwise probe the first C++ compiler of the machine."""
    program = tree.compiler_root / "bin" / "acpp"
    program.parent.mkdir()
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    program.chmod(0o755)
    (program.parent / "acpp.exe").write_text("", encoding="utf-8")

    result = tree.configure("report(compiler ${CMAKE_CXX_COMPILER})", "", "sushi_toolchain_bootstrap()",
                            SUSHI_SYCL_TOOLCHAIN="adaptivecpp",
                            CMAKE_PROGRAM_PATH=program.parent.as_posix())

    assert Path(reported(result)["compiler"]).stem == "acpp"


@pytest.mark.parametrize("toolchain, said_by_linker", [("intel-llvm", "FALSE"), ("oneapi", "FALSE"),
                                                       ("adaptivecpp", ""), ("sushisycl", "")])
def test_a_driver_that_unpacks_objects_for_one_link_keeps_them_out_of_the_build(tree, toolchain, said_by_linker):
    """On Linux each build of SushiRuntime linked its 37 programs again, since those objects were gone."""
    values = tree.report("report(depends ${CMAKE_LINK_DEPENDS_USE_LINKER})", toolchain,
                         "sushi_sycl_select_toolchain()")
    assert values["depends"] == said_by_linker


def test_intel_llvm_gives_the_device_pass_to_the_kernel_unit_alone(tree):
    """A host unit with -fsycl compiles once more for every device."""
    values = tree.report(K_DEVICES + K_TARGETS, "intel-llvm")

    assert values["spelled"] == "spir64;nvidia_gpu_sm_61;amd_gpu_gfx1036"
    assert values["kernel.options"].startswith(f"-fsycl;{K_PUBLISHED};-Xarch_device;-O3")
    assert values["kernels.COMPILE_OPTIONS"] == ""
    assert values["kernels.LINK_OPTIONS"].startswith(f"-fsycl;{K_PUBLISHED};-O3")
    assert values["linker.LINK_OPTIONS"] == values["kernels.LINK_OPTIONS"]
    assert values["whole.COMPILE_OPTIONS"] == K_KERNEL_OPTIONS


@pytest.mark.parametrize("device, stated", [("amd_gpu_gfx1036", os.name == "nt"),
                                            ("nvidia_gpu_sm_86", False)])
def test_amd_kernels_of_windows_take_the_wide_characters_of_the_device_libraries(
        tree, device, stated):
    """The device link of AMD refuses bitcode that disagrees about the size of wchar_t."""
    values = tree.report("sushi_sycl_load_package()\nadd_executable(whole main.cpp)\n"
                         "sushi_sycl_target(whole)\nreport_target(whole COMPILE_OPTIONS)\n"
                         "report_target(whole LINK_OPTIONS)\n", "intel-llvm",
                         SUSHI_SYCL_TARGETS=device)

    found = [K_WIDE_CHARACTERS in values[f"whole.{kind}_OPTIONS"] for kind in ("COMPILE", "LINK")]
    assert found == [stated, stated]


def test_intel_llvm_links_a_host_program_with_the_runtime_and_no_device_code(tree):
    """A device link of a program without a kernel costs seconds and links nothing."""
    values = tree.report(K_DEVICES + K_TARGETS, "intel-llvm")

    assert values["host.LINK_OPTIONS"] == ""
    assert values["host.LINK_LIBRARIES"] == K_BEFORE_SYCL + tree.host_library.as_posix()


def test_intel_llvm_without_its_headers_gives_every_unit_the_device_pass(tree):
    """A unit without -fsycl could not find <sycl/sycl.hpp> there."""
    tree.header.unlink()

    values = tree.report(K_DEVICES + "add_executable(linker main.cpp)\n"
                         "sushi_sycl_target(linker DEVICE_LINK)\n"
                         "report_target(linker COMPILE_OPTIONS)\n", "intel-llvm")

    assert values["linker.COMPILE_OPTIONS"] == K_KERNEL_OPTIONS


def test_oneapi_registers_a_target_and_gives_every_unit_the_devices(tree):
    """Its package takes whole targets, so a target that links device code is compiled for it."""
    values = tree.report(K_DEVICES + K_TARGETS, "oneapi")

    assert values["calls"] == ("[TARGET kernels SOURCES kernel.cpp][TARGET linker][TARGET whole]"
                               "[TARGET archive SOURCES kernel.cpp]")
    for target in ("kernels", "linker", "whole"):
        assert values[f"{target}.COMPILE_OPTIONS"] == K_KERNEL_OPTIONS
        assert values[f"{target}.LINK_OPTIONS"].startswith(f"-fsycl;{K_PUBLISHED};-O3")
    assert values["host.COMPILE_OPTIONS"] + values["host.LINK_OPTIONS"] == ""


def test_adaptivecpp_registers_every_target_and_links_no_device_code(tree):
    """acpp takes its devices from the call, so a target without it would see other ones."""
    values = tree.report(K_DEVICES + K_TARGETS, "adaptivecpp")

    assert values["calls"] == ("[TARGET kernels SOURCES kernel.cpp][TARGET linker][TARGET host]"
                               "[TARGET whole][TARGET archive SOURCES kernel.cpp]")
    assert values["kernels.COMPILE_OPTIONS"] + values["kernels.LINK_OPTIONS"] == ""
    assert values["archive.INTERFACE_LINK_OPTIONS"] == ""


def test_sushisycl_compiles_the_kernel_units_and_links_nothing_for_a_device(tree):
    """The images are in the objects, so a device link would be time for nothing."""
    values = tree.report(K_DEVICES + K_TARGETS, "sushisycl")

    assert values["spelled"] == "nvidia_gpu_sm_61;nvidia_gpu_sm_86;amd_gpu_gfx1036;host"
    assert values["calls"] == ("[TARGET kernels SOURCES kernel.cpp][TARGET whole]"
                               "[TARGET archive SOURCES kernel.cpp]")
    assert values["linker.LINK_LIBRARIES"] == "IntelSYCL::SYCL_CXX"
    assert values["host.LINK_LIBRARIES"] == "IntelSYCL::SYCL_CXX"
    assert values["kernels.LINK_OPTIONS"] + values["archive.INTERFACE_LINK_OPTIONS"] == ""


@pytest.mark.parametrize("toolchain, answer, handed_on", [
    ("sushisycl", "TRUE", True), ("adaptivecpp", "FALSE", False), ("oneapi", "FALSE", False),
    ("intel-llvm", "FALSE", False),
])
def test_only_a_toolchain_that_precompiles_kernels_gets_the_donor_of_a_header(
        tree, toolchain, answer, handed_on):
    """AdaptiveCpp's function would take the argument for a source of the target."""
    values = tree.report(
        K_DEVICES + "sushi_sycl_precompiles_kernels(precompiles)\nreport(precompiles ${precompiles})\n"
        "add_library(donor STATIC main.cpp)\nsushi_sycl_target(donor)\n"
        "add_library(kernels STATIC kernel.cpp)\n"
        "sushi_sycl_target(kernels DEVICE_SOURCES kernel.cpp PRECOMPILED_FROM donor)\n"
        'get_property(calls GLOBAL PROPERTY SYCL_CALLS)\nstring(REPLACE ";" " " calls "${calls}")\n'
        'report(calls "${calls}")\n', toolchain)

    assert values["precompiles"] == answer
    assert ("PRECOMPILED_FROM donor" in values["calls"]) == handed_on


@pytest.mark.parametrize("gate, launcher, before_the_driver", [
    ("gate;state;--", "gate;state;--", "gate;state;--cache-option;--passthrough-launcher;--"),
    ("gate;state;--cache;ccache;--", "gate;state;--cache;ccache;--",
     "gate;state;--cache;ccache;--cache-option;--passthrough-launcher;--"),
    ("gate;state;--", "ccache", ""),
    ("", "", ""),
])
def test_the_memory_gate_runs_sushisycls_driver_and_a_cache_does_not(
        tree, gate, launcher, before_the_driver):
    """Both passes of a unit take memory, and the gate counts what it starts."""
    values = tree.report(
        K_DEVICES +
        f'set(SUSHI_BUILD_GATE "{gate}")\n'
        f'set(CMAKE_CXX_COMPILER_LAUNCHER "{launcher}")\n'
        "function(add_sycl_to_target)\n"
        "    report(launcher ${SUSHISYCL_DRIVER_LAUNCHER})\n"
        "endfunction()\n"
        "add_executable(kernels main.cpp kernel.cpp)\n"
        "sushi_sycl_target(kernels DEVICE_SOURCES kernel.cpp)\n", "sushisycl")

    assert values["launcher"] == before_the_driver


def test_the_gate_reads_the_option_cmake_gives_the_driver(tree):
    """The launcher the CLI writes comes back from CMake as a line the gate takes."""
    launcher = build_admission.launcher_defines(Path("build"), "ccache")[-1].split("=", 1)[1]
    values = tree.report(
        f'set(SUSHI_BUILD_GATE "{launcher}")\n'
        f'set(CMAKE_CXX_COMPILER_LAUNCHER "{launcher}")\n'
        "sushi_build_gate(gate CACHE_OPTION --by)\n"
        "report(gate ${gate})\n", "sushisycl")

    argv = [*values["gate"].split(";")[2:], "driver"]
    _, command, cache = build_gate.parse_command_line(argv)

    assert (command, cache.program, cache.option) == (["driver"], "ccache", "--by")


@pytest.mark.parametrize("toolchain, spelled", [
    ("intel-llvm", "-fsycl-targets=spir64,nvidia_gpu_sm_86"),
    ("oneapi", "-fsycl-targets=spir64,nvidia_gpu_sm_86"),
])
def test_stated_devices_replace_those_of_the_packages(tree, toolchain, spelled):
    """A person who names one GPU waits for one GPU."""
    values = tree.report(K_DEVICES + "sushi_sycl_device_options(compile link)\n"
                         "report(compile ${compile})\n", toolchain,
                         SUSHI_SYCL_TARGETS="cpu;nvidia_gpu_sm_86")

    assert values["compile"] == f"-fsycl;{spelled};SHELL:-Xarch_device -O3"


def test_adaptivecpp_states_its_devices_before_its_package_is_found(tree):
    """The package reads ACPP_TARGETS once, when it is found."""
    body = K_DEVICES + "get_property(seen GLOBAL PROPERTY ACPP_TARGETS_SEEN)\nreport(seen ${seen})\n"

    values = tree.report(body, "adaptivecpp")

    assert values["seen"] == values["spelled"] == "generic;cuda:sm_61,sm_86;hip:gfx1036"


def test_adaptivecpp_takes_stated_devices_before_its_package_is_found(tree):
    """A library above finds the package through the one that brings it, and publishes nothing."""
    body = ("sushi_sycl_load_package()\nget_property(seen GLOBAL PROPERTY ACPP_TARGETS_SEEN)\n"
            "report(seen ${seen})\n")

    values = tree.report(body, "adaptivecpp", "sushi_toolchain_bootstrap()",
                         SUSHI_SYCL_TARGETS="cpu;nvidia_gpu_sm_86")

    assert values["seen"] == "generic;cuda:sm_86"


def test_adaptivecpp_follows_the_devices_of_the_next_configure(tree):
    """The first answer stayed in the cache and outlived the devices it came from."""
    tree.report(K_DEVICES, "adaptivecpp")

    values = tree.report(K_DEVICES.replace("cpu nvidia_gpu_sm_61 nvidia_gpu_sm_86", "cpu"),
                         "adaptivecpp")

    assert values["spelled"] == "generic;hip:gfx1036"


def test_adaptivecpp_keeps_the_targets_a_caller_states(tree):
    """A preset's targets win over the detected GPUs, on the second configure too."""
    tree.report(K_DEVICES, "adaptivecpp", ACPP_TARGETS="omp")

    assert tree.report(K_DEVICES, "adaptivecpp")["spelled"] == "omp"


def test_adaptivecpp_says_that_it_leaves_an_intel_device_unused(tree):
    """The build would look like an ahead-of-time one otherwise."""
    result = tree.configure(K_DEVICES.replace("cpu", "cpu spir64_gen"), "acpp",
                            SUSHI_SYCL_TOOLCHAIN="adaptivecpp")

    assert "leaves spir64_gen unused" in said(result)


@pytest.mark.parametrize("stated, seen", [
    ({}, "generic;cuda:sm_61"), ({"ACPP_TARGETS": "omp"}, "omp"),
    ({"SUSHI_SYCL_TARGETS": "nvidia_gpu_sm_86"}, "cuda:sm_86"),
])
def test_adaptivecpp_compiles_a_consumer_for_the_devices_of_its_library(tree, stated, seen):
    """The consumer's kernels reach the GPUs of the library it links, unless it names others."""
    values = tree.report(K_CONSUMER, "adaptivecpp", "sushi_toolchain_bootstrap()", **stated)

    assert values["seen"] == seen


@pytest.mark.parametrize("before", ["", "sushi_toolchain_bootstrap()"])
def test_adaptivecpp_follows_a_library_built_again_for_other_devices(tree, before):
    """The package keeps its devices in the cache, where the first library's list outlived it."""
    tree.report(K_CONSUMER, "adaptivecpp", before)

    values = tree.report(K_CONSUMER.replace("sm_61", "sm_86"), "adaptivecpp", before)

    assert values["seen"] == "generic;cuda:sm_86"


@pytest.mark.parametrize("package", ["", "generic;cuda:sm_61"])
def test_adaptivecpp_refuses_devices_stated_after_its_package_was_found(tree, package):
    """The units would compile for the devices of the package without a word."""
    body = (f'set(SUSHI_SYCL_PACKAGE_DEVICES "{package}")\n'
            "sushi_sycl_load_package()\nset(SUSHI_SYCL_TARGETS nvidia_gpu_sm_86)\n"
            "add_library(kernels INTERFACE)\nsushi_sycl_target(kernels)\n")

    result = tree.configure(body, "acpp", SUSHI_SYCL_TOOLCHAIN="adaptivecpp")

    assert "'cuda:sm_86' comes too late" in said(result)
    assert '-DACPP_TARGETS="cuda:sm_86"' in said(result)


def test_sushisycl_refuses_a_target_of_another_driver(tree):
    """The word would reach the driver and fail in every unit."""
    result = tree.configure(K_DEVICES.replace("amd_gpu_gfx1036", "amdgcn-amd-amdhsa"), "clang++",
                            SUSHI_SYCL_TOOLCHAIN="sushisycl")

    assert result.returncode != 0
    assert "SushiSYCL compiles for no 'amdgcn-amd-amdhsa'" in said(result)


@pytest.mark.parametrize("toolchain, per_source, driver_options, cuda_arch", [
    ("intel-llvm", "TRUE", "TRUE", "TRUE"), ("oneapi", "FALSE", "TRUE", "TRUE"),
    ("adaptivecpp", "FALSE", "FALSE", "FALSE"), ("sushisycl", "TRUE", "FALSE", "TRUE"),
])
def test_a_library_can_ask_how_its_units_are_compiled(tree, toolchain, per_source, driver_options,
                                                      cuda_arch):
    """A library shares a precompiled header, splits a device link or picks a kernel by the answer."""
    values = tree.report("sushi_sycl_per_source(per_source)\nreport(per_source ${per_source})\n"
                         "sushi_sycl_takes_driver_options(driver)\nreport(driver ${driver})\n"
                         "sushi_sycl_names_cuda_arch(cuda)\nreport(cuda ${cuda})\n", toolchain)

    assert values == {"per_source": per_source, "driver": driver_options, "cuda": cuda_arch}


def test_the_options_of_an_interface_target_replace_the_devices(tree):
    """A library with options of its own for its kernels states them once."""
    values = tree.report(
        "add_library(own INTERFACE)\ntarget_compile_options(own INTERFACE -fsycl -Xown)\n"
        "target_link_options(own INTERFACE -fsycl -Xown-link)\n"
        "add_executable(kernels kernel.cpp)\n"
        "sushi_sycl_target(kernels DEVICE_SOURCES kernel.cpp OPTIONS_OF own)\n"
        "get_source_file_property(options kernel.cpp COMPILE_OPTIONS)\nreport(options ${options})\n"
        "report_target(kernels LINK_OPTIONS)\n", "intel-llvm")

    assert values == {"options": "-fsycl;-Xown", "kernels.LINK_OPTIONS": "-fsycl;-Xown-link"}


def test_a_compiler_without_the_driver_keeps_the_devices_a_library_chose(tree):
    """icx-cl compiled for SPIR-V alone while the host believed the images of the choice existed."""
    result = tree.configure(
        "sushi_sycl_load_package()\nadd_library(own INTERFACE)\n"
        "add_executable(kernels kernel.cpp)\nset(SUSHI_SYCL_TARGETS nvidia_gpu_sm_86)\n"
        "sushi_sycl_target(kernels DEVICE_SOURCES kernel.cpp OPTIONS_OF own)\n"
        "report_target(kernels COMPILE_OPTIONS)\nreport_target(kernels LINK_OPTIONS)\n",
        "icx-cl", SUSHI_SYCL_TOOLCHAIN="oneapi")

    devices = "-fsycl-targets=nvidia_gpu_sm_86"
    assert reported(result) == {"kernels.COMPILE_OPTIONS": devices, "kernels.LINK_OPTIONS": devices}


def test_a_device_source_the_target_does_not_have_is_refused(tree):
    """CMake sets the options of a unit nobody compiles without a word."""
    result = tree.configure("add_executable(program main.cpp)\n"
                            "sushi_sycl_target(program DEVICE_SOURCES kernel.cpp)\n", "clang++")

    assert result.returncode != 0
    assert "DEVICE_SOURCES names 'kernel.cpp', which is no source of program" in said(result)


@pytest.mark.parametrize("spelling", ["kernel.cpp", "${CMAKE_CURRENT_SOURCE_DIR}/kernel.cpp"])
@pytest.mark.parametrize("listed", ["kernel.cpp", "${CMAKE_CURRENT_SOURCE_DIR}/kernel.cpp"])
def test_a_device_source_is_known_by_either_spelling(tree, spelling, listed):
    """One file has a relative and an absolute name."""
    values = tree.report(f"add_executable(program {listed})\n"
                         f"sushi_sycl_target(program DEVICE_SOURCES {spelling})\nreport(done yes)\n",
                         "intel-llvm")

    assert values == {"done": "yes"}


@pytest.mark.parametrize("toolchain, patterns, folder", [
    ("intel-llvm", "sycl.dll;sycl[0-9].dll;sycl[0-9][0-9].dll", "compiler"),
    ("oneapi", "sycl.dll;sycl[0-9].dll;sycl[0-9][0-9].dll", "compiler"),
    ("adaptivecpp", "", "compiler"),
    ("sushisycl", "sushisycl.dll;sushisycl_backend_*.dll", "/sushisycl/bin"),
])
def test_the_runtime_of_a_toolchain_is_named_with_its_folder(tree, toolchain, patterns, folder):
    """The libraries beside SushiSYCL's host compiler are another toolchain's."""
    values = tree.report("sushi_sycl_load_package()\n"
                         "sushi_sycl_runtime_files(patterns optional folder)\n"
                         "report(patterns \"${patterns}\")\nreport(folder ${folder})\n", toolchain)

    expected = (tree.compiler_root / "bin").as_posix() if folder == "compiler" else folder
    assert values == {"patterns": patterns, "folder": expected}


@pytest.mark.parametrize("toolchain", sorted(K_COMPILERS))
def test_the_package_file_works_without_these_modules(tree, tmp_path, toolchain):
    """A library installs it, and a consumer without sushicore includes it."""
    copied = tmp_path / "Installed.cmake"
    tree.report("sushi_sycl_package_file(file)\nreport(file ${file})\n"
                f'configure_file("${{file}}" "{copied.as_posix()}" COPYONLY)\n', toolchain)
    assert not re.search(r"sushi_\w+\(", copied.read_text(encoding="utf-8"))

    values = tree.report(f'include("{copied.as_posix()}")\n'
                         "report_target(IntelSYCL::SYCL_CXX IMPORTED_GLOBAL)\n"
                         "add_library(consumer INTERFACE)\nadd_sycl_to_target(TARGET consumer)\n",
                         toolchain)

    assert values == {"IntelSYCL::SYCL_CXX.IMPORTED_GLOBAL": "TRUE"}


def test_a_consumer_of_intel_llvm_finds_the_files_of_its_own_compiler(tree):
    """A unit and a link without -fsycl need both, and no path of the build machine is installed."""
    values = tree.report("sushi_sycl_load_package()\n"
                         "report_target(IntelSYCL::SYCL_CXX INTERFACE_INCLUDE_DIRECTORIES)\n"
                         "report_target(IntelSYCL::SYCL_CXX INTERFACE_LINK_LIBRARIES)\n",
                         "intel-llvm")

    assert values == {
        "IntelSYCL::SYCL_CXX.INTERFACE_INCLUDE_DIRECTORIES":
            (tree.compiler_root / "include").resolve().as_posix(),
        "IntelSYCL::SYCL_CXX.INTERFACE_LINK_LIBRARIES":
            K_BEFORE_SYCL + tree.host_library.resolve().as_posix()}


@pytest.mark.parametrize("stated, compiled", [
    ({}, "nvidia_gpu_sm_86;host"), ({"SUSHISYCL_TARGETS": "host"}, "host"),
])
def test_a_consumer_of_sushisycl_compiles_for_the_devices_of_the_library(tree, stated, compiled):
    """A kernel compiled for fewer devices than the library is missing on the others."""
    values = tree.report('set(SUSHI_SYCL_PACKAGE_DEVICES "nvidia_gpu_sm_86;host")\n'
                         "sushi_sycl_load_package()\nreport(devices ${SUSHISYCL_TARGETS})\n",
                         "sushisycl", **stated)

    assert values == {"devices": compiled}
