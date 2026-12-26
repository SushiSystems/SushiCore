# sycl_tree.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""A CMake project configured with one SYCL toolchain, and what its targets were given.

No SYCL compiler is needed: the project enables no language, the packages of the toolchains are
stand-ins that record each call, and the folder of the compiler holds the files a toolchain looks for.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sushicore.cmake_modules import K_CMAKE_MODULES

#: The compiler each toolchain is configured with.
K_COMPILERS = {
    "intel-llvm": "clang++",
    "adaptivecpp": "acpp",
    "oneapi": "icpx",
    "sushisycl": "clang++",
}

#: The library of the SYCL runtime a host program links, as each system names it.
K_HOST_LIBRARY = "sycl.lib" if sys.platform == "win32" else "libsycl.so"

#: Seconds one configure may take.
K_CONFIGURE_SECONDS = 60

_K_RECORD = """
function(add_sycl_to_target)
    set_property(GLOBAL APPEND_STRING PROPERTY SYCL_CALLS "[${ARGV}]")
endfunction()
"""

_K_PACKAGES = {
    "AdaptiveCpp": _K_RECORD + """
set(ACPP_TARGETS "${ACPP_TARGETS}" CACHE STRING "The devices of the package")
set_property(GLOBAL PROPERTY ACPP_TARGETS_SEEN "${ACPP_TARGETS}")
add_library(AdaptiveCpp::acpp-rt INTERFACE IMPORTED GLOBAL)
""",
    "IntelSYCL": _K_RECORD + "add_library(IntelSYCL::SYCL_CXX INTERFACE IMPORTED)\n",
    "SushiSYCL": _K_RECORD + """
add_library(SushiSYCL::SushiSYCL SHARED IMPORTED)
set_target_properties(SushiSYCL::SushiSYCL PROPERTIES
    IMPORTED_LOCATION /sushisycl/bin/sushisycl.dll)
add_executable(SushiSYCL::Compiler IMPORTED)
function(sushisycl_expand_targets out word)
    set(${out} host nvidia_gpu_sm_75-generic amd_gpu_gfx10-1-generic amd_gpu_gfx11-generic spir64
        PARENT_SCOPE)
endfunction()
""",
}

_K_PREAMBLE = """
function(report name)
    message(STATUS "REPORT ${name}=${ARGN}")
endfunction()
function(report_target target property)
    get_target_property(value ${target} ${property})
    report("${target}.${property}" ${value})
endfunction()
"""


class SyclTree:
    """A project of a few files, configured with one toolchain."""

    def __init__(self, folder: Path, cmake: str) -> None:
        """Writes the packages, the compiler's folder and two sources into *folder*."""
        self._folder = folder
        self._cmake = cmake
        for name, text in _K_PACKAGES.items():
            package = folder / "prefix" / "lib" / "cmake" / name
            package.mkdir(parents=True)
            (package / f"{name}Config.cmake").write_text(text, encoding="utf-8")
        self.compiler_root = folder / "compiler"
        self.header = self.compiler_root / "include" / "sycl" / "sycl.hpp"
        self.host_library = self.compiler_root / "lib" / K_HOST_LIBRARY
        for path in (self.header, self.host_library, folder / "main.cpp", folder / "kernel.cpp"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("", encoding="utf-8")

    def add_compiler(self, name: str, refused: tuple[str, ...]) -> str:
        """Writes a driver that refuses each device whose name ends in one of *refused*.

        Returns its file name, which configure() takes as the compiler.
        """
        path = self.compiler_root / "bin" / (f"{name}.bat" if os.name == "nt" else name)
        path.parent.mkdir(exist_ok=True)
        words = "|".join(refused)
        script = (f"import re, sys\n"
                  f"targets = [a for a in sys.argv[1:] if a.startswith('-fsycl-targets=')]\n"
                  f"if re.search(r'({words})$', targets[0]):\n"
                  f"    sys.exit('error: SYCL target is invalid: ' + targets[0])\n")
        (path.parent / "driver.py").write_text(script, encoding="utf-8")
        run = f'"{Path(sys.executable).as_posix()}" -I "{(path.parent / "driver.py").as_posix()}"'
        path.write_text(f"@{run} %*\r\n" if os.name == "nt" else f'#!/bin/sh\nexec {run} "$@"\n',
                        encoding="utf-8", newline="")
        path.chmod(0o755)
        return path.name

    def configure(self, body: str, compiler: str, before: str = "",
                  **cache: str) -> subprocess.CompletedProcess:
        """Runs *before*, project() and *body* with the *compiler* and the *cache* entries.

        CMake cannot generate the programs of a project without a language, so the exit code says
        nothing of a configure that went through; report() lines do.
        """
        (self._folder / "CMakeLists.txt").write_text(
            "cmake_minimum_required(VERSION 3.29)\n"
            f'list(APPEND CMAKE_MODULE_PATH "{K_CMAKE_MODULES.as_posix()}")\n'
            "set(SUSHI_SYCL_DEVICE_LINK_JOBS 4)\n"
            "include(SushiBuild)\n"
            f"{before}\nproject(sycl_tree NONE)\n{_K_PREAMBLE}{body}", encoding="utf-8")
        # A generator that asks nothing of the machine; without one Windows searches Visual Studio.
        arguments = [self._cmake, "-S", str(self._folder), "-B", str(self._folder / "build"),
                     "-G", "Unix Makefiles", f"-DCMAKE_MAKE_PROGRAM={Path(self._cmake).as_posix()}",
                     f"-DCMAKE_PREFIX_PATH={(self._folder / 'prefix').as_posix()}"]
        if compiler:
            path = self.compiler_root / "bin" / compiler
            arguments.append(f"-DCMAKE_CXX_COMPILER={path.as_posix()}")
        arguments += [f"-D{name}={value}" for name, value in cache.items()]
        return subprocess.run(arguments, capture_output=True, text=True, check=False,
                              timeout=K_CONFIGURE_SECONDS)

    def report(self, body: str, toolchain: str, before: str = "", **cache: str) -> dict[str, str]:
        """Returns what *body* reported after the configure stated *toolchain*, by name."""
        return reported(self.configure(body, K_COMPILERS[toolchain], before,
                                       SUSHI_SYCL_TOOLCHAIN=toolchain, **cache))


def reported(result: subprocess.CompletedProcess) -> dict[str, str]:
    """Returns the values of the report() lines of *result*, an unset one as an empty text."""
    values = {}
    for line in result.stdout.splitlines():
        if "REPORT " in line:
            name, _, value = line.split("REPORT ", 1)[1].partition("=")
            values[name] = "" if value.endswith("NOTFOUND") else value
    assert values, result.stderr
    return values


def said(result: subprocess.CompletedProcess) -> str:
    """Returns what *result* printed, with CMake's line wrapping read as one space."""
    return " ".join((result.stdout + result.stderr).split())
