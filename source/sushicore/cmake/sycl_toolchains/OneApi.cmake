# OneApi.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# oneapi: Intel oneAPI, icpx on Linux and icx-cl on Windows. The answers this file gives are listed
# in SushiSyclToolchains.cmake.
#
# Its package gives -fsycl to whole targets through add_sycl_to_target(). icpx takes the options of
# DPC++'s driver. icx-cl reads its command line as cl does and is given the devices alone.

include("${CMAKE_CURRENT_LIST_DIR}/Dpcpp.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/WholeTarget.cmake")

function(sushi_sycl_toolchain_find_compiler out)
    set(compiler "")
    if(WIN32 AND DEFINED ENV{CMPLR_ROOT})
        set(compiler "$ENV{CMPLR_ROOT}/bin/icx-cl.exe")
    elseif(NOT WIN32)
        find_program(SUSHI_ICPX NAMES icpx)
        set(compiler "${SUSHI_ICPX}")
    endif()
    set(${out} "${compiler}" PARENT_SCOPE)
endfunction()

# icx-cl needs its runtime library folders on the linker's search line to survive CMake's compiler
# probe (LNK1104). They are taken from the compiler's own folder.
macro(sushi_sycl_toolchain_prepare_project)
    _sushi_dpcpp_prepare_project()
    if(WIN32 AND CMAKE_CXX_COMPILER MATCHES "icx-cl")
        get_filename_component(_sushi_compiler_folder "${CMAKE_CXX_COMPILER}" DIRECTORY)
        get_filename_component(_sushi_compiler_root "${_sushi_compiler_folder}" DIRECTORY)
        foreach(_sushi_library_folder "${_sushi_compiler_root}/lib"
                                      "${_sushi_compiler_root}/lib/intel64")
            if(EXISTS "${_sushi_library_folder}")
                foreach(_sushi_kind IN ITEMS EXE SHARED MODULE)
                    string(APPEND CMAKE_${_sushi_kind}_LINKER_FLAGS
                        " /Qoption,link,/LIBPATH:\"${_sushi_library_folder}\"")
                endforeach()
            endif()
        endforeach()
        string(APPEND CMAKE_CXX_FLAGS " -fsycl")
        list(APPEND CMAKE_PREFIX_PATH "${_sushi_compiler_root}/lib/cmake/IntelSYCL")
    endif()
endmacro()

function(sushi_sycl_toolchain_per_source out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_precompiles_kernels out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_takes_driver_options out)
    get_filename_component(program "${CMAKE_CXX_COMPILER}" NAME)
    if(program MATCHES "^icx-cl" OR CMAKE_CXX_COMPILER_FRONTEND_VARIANT STREQUAL "MSVC")
        set(${out} FALSE PARENT_SCOPE)
    else()
        set(${out} TRUE PARENT_SCOPE)
    endif()
endfunction()

function(sushi_sycl_toolchain_names_cuda_arch out)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_links_modules out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_options out_compile out_link)
    sushi_sycl_toolchain_takes_driver_options(takes_driver_options)
    if(takes_driver_options)
        _sushi_dpcpp_options(compile link)
    else()
        _sushi_dpcpp_devices(compile link)
    endif()
    set(${out_compile} "${compile}" PARENT_SCOPE)
    set(${out_link} "${link}" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_compile target sources options)
    _sushi_sycl_compile_whole_target(${target} "${sources}")
    target_compile_options(${target} PRIVATE ${options})
endfunction()

function(sushi_sycl_toolchain_host target)
    _sushi_sycl_link_sycl_package(${target})
endfunction()

function(sushi_sycl_toolchain_link_module library module units)
endfunction()

function(sushi_sycl_toolchain_takes_device out device)
    _sushi_dpcpp_takes_device(answer "${device}")
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_brings_gpu_tools out device)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_portable_devices out)
    _sushi_dpcpp_portable_devices(devices)
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_spell_devices out)
    _sushi_dpcpp_spell_devices(devices ${ARGN})
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_publish_devices out target devices options build_options precise)
    _sushi_dpcpp_publish_devices(spelled ${target}
        "${devices}" "${options}" "${build_options}" "${precise}")
    set(${out} "${spelled}" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_runtime out_patterns out_optional out_folder)
    _sushi_dpcpp_runtime(patterns optional folder)
    set(${out_patterns} "${patterns}" PARENT_SCOPE)
    set(${out_optional} "${optional}" PARENT_SCOPE)
    set(${out_folder} "${folder}" PARENT_SCOPE)
endfunction()
