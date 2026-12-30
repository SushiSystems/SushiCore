# IntelLlvm.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# intel-llvm: the clang++ of intel/llvm with -fsycl. The answers this file gives are listed in
# SushiSyclToolchains.cmake.
#
# -fsycl is an option of one unit, so a unit without a kernel compiles for the host and finds
# <sycl/sycl.hpp> through the folder beside the compiler. -fsycl-link turns the device code of a few
# objects into one host object, which links a module on its own.

include("${CMAKE_CURRENT_LIST_DIR}/Dpcpp.cmake")

function(sushi_sycl_toolchain_find_compiler out)
    find_program(SUSHI_CLANGXX NAMES clang++)
    set(${out} "${SUSHI_CLANGXX}" PARENT_SCOPE)
endfunction()

macro(sushi_sycl_toolchain_prepare_project)
    _sushi_dpcpp_prepare_project()
endmacro()

# Without the headers beside the compiler a host unit cannot find <sycl/sycl.hpp>.
function(sushi_sycl_toolchain_per_source out)
    sushi_sycl_include_dir(include_dir)
    if(include_dir)
        set(${out} TRUE PARENT_SCOPE)
    else()
        set(${out} FALSE PARENT_SCOPE)
    endif()
endfunction()

function(sushi_sycl_toolchain_precompiles_kernels out)
    set(${out} FALSE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_takes_driver_options out)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_names_cuda_arch out)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_links_modules out)
    set(${out} TRUE PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_options out_compile out_link)
    _sushi_dpcpp_options(compile link)
    set(${out_compile} "${compile}" PARENT_SCOPE)
    set(${out_link} "${link}" PARENT_SCOPE)
endfunction()

function(sushi_sycl_toolchain_compile target sources options)
    sushi_sycl_toolchain_per_source(per_source)
    if(sources AND per_source)
        sushi_sycl_source_options(source_options ${options})
        set_property(SOURCE ${sources} TARGET_DIRECTORY ${target}
            APPEND PROPERTY COMPILE_OPTIONS ${source_options})
    else()
        target_compile_options(${target} PRIVATE ${options})
    endif()
endfunction()

function(sushi_sycl_toolchain_host target)
    sushi_sycl_include_dir(include_dir)
    if("${include_dir}" STREQUAL "")
        message(FATAL_ERROR
            "${target}: no sycl/sycl.hpp beside ${CMAKE_CXX_COMPILER}, so a unit compiled for the "
            "host alone cannot find the SYCL headers.")
    endif()
    target_include_directories(${target} SYSTEM PRIVATE "$<BUILD_INTERFACE:${include_dir}>")
    target_compile_definitions(${target} PRIVATE SYCL_DISABLE_FSYCL_SYCLHPP_WARNING)
    get_target_property(type ${target} TYPE)
    if(NOT type STREQUAL "INTERFACE_LIBRARY" AND NOT type STREQUAL "OBJECT_LIBRARY")
        _sushi_sycl_host_link_items(host_items)
        if(host_items)
            target_link_libraries(${target} PRIVATE ${host_items})
        endif()
    endif()
endfunction()

function(sushi_sycl_toolchain_link_module library module units)
    set(object "${CMAKE_CURRENT_BINARY_DIR}/${module}_device${CMAKE_CXX_OUTPUT_EXTENSION}")
    set(response "${CMAKE_CURRENT_BINARY_DIR}/${module}_device.rsp")
    # The names go through a file, since a long command line fails on Windows.
    file(GENERATE OUTPUT "${response}" CONTENT "\"$<JOIN:${units},\"\n\">\"\n")
    sushi_sycl_toolchain_options(device_compile device_link)
    sushi_sycl_source_options(link_words ${device_link})
    set(position_independent "")
    if(NOT WIN32)
        set(position_independent -fPIC)
    endif()
    add_custom_command(OUTPUT "${object}"
        COMMAND ${CMAKE_CXX_LINKER_LAUNCHER} "${CMAKE_CXX_COMPILER}" ${link_words}
            ${position_independent} -fsycl-link "@${response}" -o "${object}"
        DEPENDS "${units}" "${response}"
        COMMENT "Linking the device code of ${module}"
        VERBATIM COMMAND_EXPAND_LISTS)
    add_custom_target(${module}_device_object DEPENDS "${object}")
    add_dependencies(${library} ${module}_device_object)
    target_link_libraries(${library} PRIVATE "${object}")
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
