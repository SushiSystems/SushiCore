# AdaptiveCpp.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# adaptivecpp: AdaptiveCpp, whose driver is acpp. The answers this file gives are listed in
# SushiSyclToolchains.cmake.
#
# Its add_sycl_to_target() works on whole targets and puts acpp in front of every unit with the
# devices ACPP_TARGETS held when its package was found. A target without a kernel takes the call too,
# so that all units of a program see one set of devices. The objects are finished, so a binary links
# no device code.

include("${CMAKE_CURRENT_LIST_DIR}/WholeTarget.cmake")

function(sushi_sycl_toolchain_find_compiler out)
    find_program(SUSHI_ACPP NAMES acpp syclcc)
    set(${out} "${SUSHI_ACPP}" PARENT_SCOPE)
endfunction()

# The package is found after project(), so SUSHI_SYCL_TARGETS reaches ACPP_TARGETS here.
macro(sushi_sycl_toolchain_prepare_project)
    _sushi_acpp_write_targets("${SUSHI_SYCL_TARGETS}")
endmacro()

# _sushi_acpp_write_targets(<devices>)
#   Writes ACPP_TARGETS for <devices>. One that the caller or a preset stated is kept; one that a
#   configure wrote, which SUSHI_ACPP_WRITTEN_TARGETS remembers, follows the devices of this one.
function(_sushi_acpp_write_targets devices)
    if("${ACPP_TARGETS}" STREQUAL "" OR "${ACPP_TARGETS}" STREQUAL "${SUSHI_ACPP_WRITTEN_TARGETS}")
        sushi_sycl_toolchain_spell_devices(targets ${devices})
        set(ACPP_TARGETS "${targets}" CACHE STRING "AdaptiveCpp targets" FORCE)
        set(SUSHI_ACPP_WRITTEN_TARGETS "${targets}" CACHE INTERNAL
            "The ACPP_TARGETS the last configure wrote")
    endif()
endfunction()

function(sushi_sycl_toolchain_per_source out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_precompiles_kernels out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_takes_driver_options out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_names_cuda_arch out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_links_modules out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_options out_compile out_link)
    set(${out_compile} "" PARENT_SCOPE)
    set(${out_link} "" PARENT_SCOPE)
endfunction()

# _sushi_acpp_check_devices(<target>)
#   Stops when SUSHI_SYCL_TARGETS names other devices than the package was found with, since the
#   units of <target> would compile for those. An ACPP_TARGETS the caller stated wins.
function(_sushi_acpp_check_devices target)
    get_property(checked GLOBAL PROPERTY SUSHI_ACPP_CHECKED_DEVICES)
    if(NOT SUSHI_SYCL_TARGETS OR "${SUSHI_SYCL_TARGETS}" STREQUAL "${checked}"
       OR NOT "${ACPP_TARGETS}" STREQUAL "${SUSHI_ACPP_WRITTEN_TARGETS}")
        return()
    endif()
    sushi_sycl_toolchain_spell_devices(targets ${SUSHI_SYCL_TARGETS})
    if(NOT "${targets}" STREQUAL "${ACPP_TARGETS}")
        message(FATAL_ERROR
            "${target}: AdaptiveCpp was found with the devices '${ACPP_TARGETS}' and compiles every "
            "unit for them, so '${targets}' comes too late. Configure with "
            "-DACPP_TARGETS=\"${targets}\".")
    endif()
    set_property(GLOBAL PROPERTY SUSHI_ACPP_CHECKED_DEVICES "${SUSHI_SYCL_TARGETS}")
endfunction()

function(sushi_sycl_toolchain_compile target sources options)
    _sushi_acpp_check_devices(${target})
    _sushi_sycl_compile_whole_target(${target} "${sources}")
endfunction()

function(sushi_sycl_toolchain_host target)
    _sushi_sycl_compile_whole_target(${target} "")
endfunction()

function(sushi_sycl_toolchain_link_module library module units)
endfunction()

# acpp answers for no device before it compiles for it.
function(sushi_sycl_toolchain_takes_device out device)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_brings_gpu_tools out device)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

# `generic` serves the CPU and every GPU, and `cpu` is spelled so.
function(sushi_sycl_toolchain_portable_devices out)
    set(${out} cpu PARENT_SCOPE)
endfunction()

# acpp takes the architectures of one vendor in one target, hip:gfx1030,gfx1100, and refuses a
# vendor named twice. `generic` is compiled at run time for the CPU and every GPU.
function(sushi_sycl_toolchain_spell_devices out)
    set(targets "")
    set(cuda "")
    set(hip "")
    foreach(device IN LISTS ARGN)
        if(device MATCHES "^(cpu|host|spir64)$")
            list(APPEND targets generic)
        elseif(device MATCHES "^nvidia_gpu_(sm_[0-9]+)$")
            list(APPEND cuda "${CMAKE_MATCH_1}")
        elseif(device MATCHES "^amd_gpu_(gfx[0-9a-f]+)$")
            list(APPEND hip "${CMAKE_MATCH_1}")
        elseif(device MATCHES "^(spir64_|intel_gpu_)")
            message(WARNING
                "AdaptiveCpp compiles for an Intel GPU at run time and leaves ${device} unused.")
            list(APPEND targets generic)
        else()
            list(APPEND targets "${device}")
        endif()
    endforeach()
    foreach(vendor IN ITEMS cuda hip)
        if(${vendor})
            list(JOIN ${vendor} "," architectures)
            list(APPEND targets "${vendor}:${architectures}")
        endif()
    endforeach()
    list(REMOVE_DUPLICATES targets)
    set(${out} "${targets}" PARENT_SCOPE)
endfunction()

# The devices of the call reach the units only when it comes before the package is found.
function(sushi_sycl_toolchain_publish_devices out target devices options build_options precise)
    if(TARGET AdaptiveCpp::acpp-rt)
        message(FATAL_ERROR
            "sushi_sycl_publish_devices(${target}): AdaptiveCpp was found before the devices were "
            "stated, and it reads them when it is found. Call sushi_sycl_load_package() after it.")
    endif()
    if(NOT SUSHI_SYCL_TARGETS)
        _sushi_acpp_write_targets("${devices}")
    endif()
    message(STATUS "SYCL devices: ACPP_TARGETS=${ACPP_TARGETS}")
    set(${out} "${ACPP_TARGETS}" PARENT_SCOPE)
endfunction()

# No Windows package is built with AdaptiveCpp, so its libraries have no name here and an install
# says that it found none.
function(sushi_sycl_toolchain_runtime out_patterns out_optional out_folder)
    get_filename_component(folder "${CMAKE_CXX_COMPILER}" DIRECTORY)
    set(${out_patterns} "" PARENT_SCOPE)
    set(${out_optional} "" PARENT_SCOPE)
    set(${out_folder} "${folder}" PARENT_SCOPE)
endfunction()
