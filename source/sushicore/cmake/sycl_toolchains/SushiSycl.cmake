# SushiSycl.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# sushisycl: SushiSYCL, whose sushisycl++ compiles device code beside any clang++. The answers this
# file gives are listed in SushiSyclToolchains.cmake.
#
# add_sycl_to_target() of its package puts the driver in front of the units it is given and compiles
# them for the devices of SUSHISYCL_TARGETS, behind the launcher SUSHISYCL_DRIVER_LAUNCHER names.
# The device images are in the objects, so a binary has no device link and takes no link option.

include("${CMAKE_CURRENT_LIST_DIR}/WholeTarget.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/../SushiBuildGate.cmake")

function(sushi_sycl_toolchain_find_compiler out)
    find_program(SUSHI_CLANGXX NAMES clang++)
    set(${out} "${SUSHI_CLANGXX}" PARENT_SCOPE)
endfunction()

macro(sushi_sycl_toolchain_prepare_project)
endmacro()

function(sushi_sycl_toolchain_per_source out)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_precompiles_kernels out)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_takes_driver_options out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_names_cuda_arch out)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_links_modules out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_options out_compile out_link)
    set(${out_compile} "" PARENT_SCOPE)
    set(${out_link} "" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_compile target sources options)
    if(SUSHI_SYCL_TARGETS)
        sushi_sycl_toolchain_spell_devices(SUSHISYCL_TARGETS ${SUSHI_SYCL_TARGETS})
    endif()
    sushi_build_gate(SUSHISYCL_DRIVER_LAUNCHER CACHE_OPTION --passthrough-launcher)
    _sushi_sycl_compile_whole_target(${target} "${sources}" ${ARGN})
endfunction()

function(sushi_sycl_toolchain_host target)
    _sushi_sycl_link_sycl_package(${target})
endfunction()

function(sushi_sycl_toolchain_link_module library module units)
endfunction()

# The CPU is `host` and always there, since a program needs one device on every machine. An option
# of another driver has no meaning here and is refused.
# Its NVIDIA images need the memory orders of sm_70, and its AMD ones waves of 32 work-items. Every
# image names its architecture and the runtime matches it with the card, so several are kept.
function(sushi_sycl_toolchain_takes_device out device)
    if(device MATCHES "^(cpu|host|spir64|nvidia_gpu_sm_([789]|1[0-9])[0-9](-generic)?|amd_gpu_gfx1([0-9][0-9][0-9]|[0-9](-[0-9])?-generic))$")
        set(${out} TRUE PARENT_SCOPE)
    else()
        set(${out} FALSE PARENT_SCOPE)
    endif()
endfunction()

# Its driver runs ptxas and libdevice from the folder its settings name, which setup fetches, and
# needs nothing else of a CUDA toolkit. An AMD pass links the device libraries of ROCm.
function(sushi_sycl_toolchain_brings_gpu_tools out device)
    if(device MATCHES "^nvidia_gpu_sm_")
        set(${out} TRUE PARENT_SCOPE)
    else()
        set(${out} FALSE PARENT_SCOPE)
    endif()
endfunction()

# SushiSYCL's own word names one entry per family of Radeon cards, SPIR-V and the PTX of an NVIDIA
# architecture. The images of a tuned NVIDIA card hold its PTX too, so from that architecture down
# the entry would hold the same code again.
function(sushi_sycl_toolchain_portable_devices out)
    sushi_sycl_load_package()
    sushisycl_expand_targets(devices any-machine)
    list(FILTER devices EXCLUDE REGEX "^host$")
    set(tuned ${ARGN})
    list(FILTER tuned INCLUDE REGEX "^nvidia_gpu_sm_[0-9]+$")
    list(TRANSFORM tuned REPLACE "^nvidia_gpu_sm_" "")
    foreach(device IN LISTS devices)
        if(device MATCHES "^nvidia_gpu_sm_([0-9]+)-generic$")
            set(capability "${CMAKE_MATCH_1}")
            foreach(card IN LISTS tuned)
                if(card LESS_EQUAL capability)
                    list(REMOVE_ITEM devices "${device}")
                endif()
            endforeach()
        endif()
    endforeach()
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_spell_devices out)
    set(devices ${ARGN})
    list(FILTER devices EXCLUDE REGEX "^(cpu|host)$")
    list(REMOVE_DUPLICATES devices)
    foreach(device IN LISTS devices)
        if(NOT device MATCHES "^(nvidia_gpu_sm_[0-9]+(-generic)?|amd_gpu_gfx([0-9a-f]+|[0-9]+(-[0-9]+)?-generic)|spir64)$")
            message(FATAL_ERROR
                "SushiSYCL compiles for no '${device}'. It takes nvidia_gpu_sm_<n>, "
                "amd_gpu_gfx<n>, spir64 for an Intel GPU, and cpu.")
        endif()
    endforeach()
    set(${out} ${devices} host PARENT_SCOPE)
endfunction()

# The list follows the devices of every configure, so the cache never keeps those of an earlier one.
function(sushi_sycl_toolchain_publish_devices out target devices options build_options precise)
    sushi_sycl_toolchain_spell_devices(spelled ${devices})
    set(SUSHISYCL_TARGETS "${spelled}" CACHE INTERNAL "Devices sushisycl++ compiles for")
    message(STATUS "SYCL devices: SUSHISYCL_TARGETS=${spelled}")
    set(${out} "${spelled}" PARENT_SCOPE)
endfunction()

# The library opens the backends beside it by name.
function(sushi_sycl_toolchain_runtime out_patterns out_optional out_folder)
    get_target_property(library SushiSYCL::SushiSYCL LOCATION)
    get_filename_component(folder "${library}" DIRECTORY)
    set(${out_patterns} "sushisycl.dll" "sushisycl_backend_*.dll" PARENT_SCOPE)
    set(${out_optional} "" PARENT_SCOPE)
    set(${out_folder} "${folder}" PARENT_SCOPE)
endfunction()
