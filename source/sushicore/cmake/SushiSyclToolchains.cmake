# SushiSyclToolchains.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# The SYCL toolchains a build can choose, and the one it chose. SUSHI_SYCL_TOOLCHAIN names it; the
# CLI passes it, and a configure without it takes the toolchain of the packages it found, else the
# one its compiler belongs to. The reasoning is in docs/design/SYCL_TOOLCHAINS/README.md.
#
# A toolchain is one line of the table below and two files. sycl_toolchains/<File>.cmake answers
# what a build asks, and sycl_toolchains/package/<File>.cmake gives a build, and a consumer without
# these modules, IntelSYCL::SYCL_CXX and add_sycl_to_target(). Nothing else names a toolchain.
#
# sycl_toolchains/<File>.cmake defines
#   sushi_sycl_toolchain_find_compiler(<out>)        the compiler of a configure that names none
#   sushi_sycl_toolchain_prepare_project()           a macro: the variables project() and its links read
#   sushi_sycl_toolchain_per_source(<out>)           can one source of a target take the device pass
#   sushi_sycl_toolchain_precompiles_kernels(<out>)  can sources named for the devices read the header
#                                                    another target precompiles
#   sushi_sycl_toolchain_takes_driver_options(<out>) does the compiler take DPC++'s driver options
#   sushi_sycl_toolchain_names_cuda_arch(<out>)      does an NVIDIA pass define __SYCL_CUDA_ARCH__
#   sushi_sycl_toolchain_links_modules(<out>)        can the device code of one module be linked alone
#   sushi_sycl_toolchain_options(<out_compile> <out_link>)
#                                                    the options of a device unit and of a device link
#   sushi_sycl_toolchain_compile(<target> <sources> <options> [PRECOMPILED_FROM <donor>])
#                                                    compiles the sources for the devices, or every
#                                                    unit of the target when the list is empty; the
#                                                    header of <donor> comes only where the answer to
#                                                    precompiles_kernels is TRUE
#   sushi_sycl_toolchain_host(<target>)              the SYCL headers and library, for a target
#                                                    without a kernel
#   sushi_sycl_toolchain_link_module(<library> <module> <units>)
#                                                    links the device code of <module> into <library>
#   sushi_sycl_toolchain_takes_device(<out> <device>)
#                                                    can kernels be compiled for the device
#   sushi_sycl_toolchain_brings_gpu_tools(<out> <device>)
#                                                    does it compile for the device without a toolkit
#                                                    of the maker
#   sushi_sycl_toolchain_portable_devices(<out> <tuned device>...)
#                                                    the devices that reach, beside the tuned ones,
#                                                    every GPU it supports
#   sushi_sycl_toolchain_spell_devices(<out> <device>...)
#                                                    the devices as this toolchain writes them
#   sushi_sycl_toolchain_publish_devices(<out> <target> <devices> <options> <build options> <precise>)
#                                                    see sushi_sycl_publish_devices()
#   sushi_sycl_toolchain_runtime(<out_patterns> <out_optional> <out_folder>)
#                                                    see sushi_sycl_runtime_files()
#
# A package built with a toolchain says so in two global properties, so these modules name no
# package: it appends <Package>=<toolchain> to SUSHI_SYCL_PACKAGES, and sets SUSHI_SYCL_DEVICES_OF
# to the interface target whose options name its devices.

include_guard(GLOBAL)

# _sushi_sycl_declare_toolchain(<name> <File> <regex>)
#   Adds a toolchain. The regex matches the file names of the compilers it works with; a compiler
#   nobody stated a toolchain for belongs to the first one that matches.
function(_sushi_sycl_declare_toolchain name file compilers)
    set_property(GLOBAL APPEND PROPERTY SUSHI_SYCL_TOOLCHAINS "${name}")
    set_property(GLOBAL PROPERTY SUSHI_SYCL_FILE_${name} "${file}")
    set_property(GLOBAL PROPERTY SUSHI_SYCL_COMPILERS_${name} "${compilers}")
endfunction()

_sushi_sycl_declare_toolchain(intel-llvm IntelLlvm "^clang[+][+]")
_sushi_sycl_declare_toolchain(adaptivecpp AdaptiveCpp "^(acpp|syclcc)")
_sushi_sycl_declare_toolchain(oneapi OneApi "^(icpx|icx)")
# After intel-llvm: a clang++ nobody stated a toolchain for is DPC++'s.
_sushi_sycl_declare_toolchain(sushisycl SushiSycl "^clang[+][+]")

# The toolchain of a configure that states none and whose compiler belongs to none. It equals
# K_DEFAULT_TOOLCHAIN of provision/config.py.
set_property(GLOBAL PROPERTY SUSHI_SYCL_DEFAULT_TOOLCHAIN sushisycl)

# The folder of the files; a function's own folder is that of the file that defines it.
set_property(GLOBAL PROPERTY SUSHI_SYCL_TOOLCHAIN_FOLDER "${CMAKE_CURRENT_LIST_DIR}/sycl_toolchains")

# sushi_sycl_toolchain_of(<out> <compiler>)
#   Sets <out> to the toolchain <compiler> belongs to, or to nothing.
function(sushi_sycl_toolchain_of out compiler)
    set(found "")
    get_filename_component(program "${compiler}" NAME)
    get_property(names GLOBAL PROPERTY SUSHI_SYCL_TOOLCHAINS)
    foreach(name IN LISTS names)
        get_property(compilers GLOBAL PROPERTY SUSHI_SYCL_COMPILERS_${name})
        if(program MATCHES "${compilers}")
            set(found "${name}")
            break()
        endif()
    endforeach()
    set(${out} "${found}" PARENT_SCOPE)
endfunction()

# sushi_sycl_require_toolchain()
#   Loads the file of the chosen toolchain, choosing one first when the configure states none, and
#   stops when a package that was found is built with another. Every function below calls it.
function(sushi_sycl_require_toolchain)
    get_property(packages GLOBAL PROPERTY SUSHI_SYCL_PACKAGES)
    get_property(loaded GLOBAL PROPERTY SUSHI_SYCL_LOADED_TOOLCHAIN)
    if(NOT loaded)
        if("${SUSHI_SYCL_TOOLCHAIN}" STREQUAL "")
            _sushi_sycl_infer_toolchain("${packages}")
        else()
            _sushi_sycl_check_toolchain()
        endif()
        get_property(folder GLOBAL PROPERTY SUSHI_SYCL_TOOLCHAIN_FOLDER)
        get_property(file GLOBAL PROPERTY SUSHI_SYCL_FILE_${SUSHI_SYCL_TOOLCHAIN})
        include("${folder}/${file}.cmake")
        set(loaded "${SUSHI_SYCL_TOOLCHAIN}")
        set_property(GLOBAL PROPERTY SUSHI_SYCL_LOADED_TOOLCHAIN "${loaded}")
    endif()
    foreach(entry IN LISTS packages)
        string(REGEX MATCH "^([^=]+)=(.*)$" _ "${entry}")
        if(NOT CMAKE_MATCH_2 STREQUAL loaded)
            message(FATAL_ERROR
                "The ${CMAKE_MATCH_1} package is built with the ${CMAKE_MATCH_2} toolchain, and "
                "this build has SUSHI_SYCL_TOOLCHAIN=${loaded}. One program cannot hold two SYCL "
                "runtimes: build both with one of them.")
        endif()
    endforeach()
endfunction()

# _sushi_sycl_infer_toolchain(<packages>)
#   Writes SUSHI_SYCL_TOOLCHAIN for a configure that states none: the toolchain of the first
#   package, else the one the compiler belongs to, else the default one.
function(_sushi_sycl_infer_toolchain packages)
    set(chosen "")
    if(packages)
        list(GET packages 0 entry)
        string(REGEX REPLACE "^[^=]+=" "" chosen "${entry}")
    elseif(CMAKE_CXX_COMPILER)
        sushi_sycl_toolchain_of(chosen "${CMAKE_CXX_COMPILER}")
    endif()
    get_property(names GLOBAL PROPERTY SUSHI_SYCL_TOOLCHAINS)
    if(NOT chosen)
        get_property(chosen GLOBAL PROPERTY SUSHI_SYCL_DEFAULT_TOOLCHAIN)
    endif()
    list(JOIN names ", " known)
    set(SUSHI_SYCL_TOOLCHAIN "${chosen}" CACHE STRING "The SYCL toolchain: ${known}" FORCE)
    set_property(CACHE SUSHI_SYCL_TOOLCHAIN PROPERTY STRINGS ${names})
endfunction()

# _sushi_sycl_check_toolchain()
#   Refuses an unknown SUSHI_SYCL_TOOLCHAIN, and warns when the compiler is another toolchain's. The
#   stated name is obeyed; the configure would fail later with a message that names neither.
function(_sushi_sycl_check_toolchain)
    get_property(names GLOBAL PROPERTY SUSHI_SYCL_TOOLCHAINS)
    if(NOT SUSHI_SYCL_TOOLCHAIN IN_LIST names)
        list(JOIN names ", " known)
        message(FATAL_ERROR
            "Unknown SUSHI_SYCL_TOOLCHAIN='${SUSHI_SYCL_TOOLCHAIN}'. Use one of ${known}.")
    endif()
    if("${CMAKE_CXX_COMPILER}" STREQUAL "")
        return()
    endif()
    get_filename_component(program "${CMAKE_CXX_COMPILER}" NAME)
    get_property(compilers GLOBAL PROPERTY SUSHI_SYCL_COMPILERS_${SUSHI_SYCL_TOOLCHAIN})
    sushi_sycl_toolchain_of(other "${CMAKE_CXX_COMPILER}")
    if(other AND NOT program MATCHES "${compilers}")
        message(WARNING
            "SUSHI_SYCL_TOOLCHAIN=${SUSHI_SYCL_TOOLCHAIN} was requested, but CMAKE_CXX_COMPILER is "
            "'${CMAKE_CXX_COMPILER}', the compiler of ${other}. The request is obeyed; pass a "
            "matching compiler, or leave SUSHI_SYCL_TOOLCHAIN out to have it follow the compiler.")
    endif()
endfunction()

# sushi_sycl_select_toolchain()
#   Called before project() by a tree that states its toolchain: loads it, names its compiler when
#   the configure names none, and settles what CMake's compiler probe needs. A macro, since the
#   probe reads variables of the caller's scope.
macro(sushi_sycl_select_toolchain)
    sushi_sycl_require_toolchain()
    if("${CMAKE_CXX_COMPILER}" STREQUAL "")
        sushi_sycl_toolchain_find_compiler(_sushi_sycl_compiler)
        if(_sushi_sycl_compiler)
            set(CMAKE_CXX_COMPILER "${_sushi_sycl_compiler}" CACHE FILEPATH "CXX compiler")
        endif()
        unset(_sushi_sycl_compiler)
    endif()
    sushi_sycl_toolchain_prepare_project()
endmacro()

# sushi_sycl_package_file(<out>)
#   Sets <out> to the file a library installs for its consumers, which gives them
#   IntelSYCL::SYCL_CXX and add_sycl_to_target() of the chosen toolchain. SUSHI_SYCL_PACKAGE_DEVICES,
#   set before it is included, holds the devices the library was built for.
function(sushi_sycl_package_file out)
    sushi_sycl_require_toolchain()
    get_property(folder GLOBAL PROPERTY SUSHI_SYCL_TOOLCHAIN_FOLDER)
    get_property(file GLOBAL PROPERTY SUSHI_SYCL_FILE_${SUSHI_SYCL_TOOLCHAIN})
    set(${out} "${folder}/package/${file}.cmake" PARENT_SCOPE)
endfunction()

# sushi_sycl_load_package()
#   Called after project() and sushi_sycl_publish_devices() by the library of a stack that compiles
#   SYCL first: gives it what sushi_sycl_package_file() gives its consumers. A macro, since a package
#   sets variables.
macro(sushi_sycl_load_package)
    sushi_sycl_package_file(_sushi_sycl_package_file)
    include("${_sushi_sycl_package_file}")
    unset(_sushi_sycl_package_file)
endmacro()
