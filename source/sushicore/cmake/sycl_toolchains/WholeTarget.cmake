# WholeTarget.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# What the toolchains whose package brings add_sycl_to_target() share: the call, and the headers of
# a target that compiles nothing for a device.

# _sushi_sycl_compile_whole_target(<target> <sources> [<argument>...])
#   Gives <sources> of <target>, or the whole target when the list is empty, to
#   add_sycl_to_target(), with every <argument> after them.
function(_sushi_sycl_compile_whole_target target sources)
    if(NOT COMMAND add_sycl_to_target)
        message(FATAL_ERROR
            "${target}: SUSHI_SYCL_TOOLCHAIN=${SUSHI_SYCL_TOOLCHAIN} compiles kernels with the "
            "add_sycl_to_target() of its package, and none is loaded. Find the package of the "
            "library that brings it, or call sushi_sycl_load_package(), before the first target.")
    endif()
    if(sources)
        add_sycl_to_target(TARGET ${target} SOURCES ${sources} ${ARGN})
    else()
        add_sycl_to_target(TARGET ${target} ${ARGN})
    endif()
endfunction()

# _sushi_sycl_link_sycl_package(<target>)
#   Gives <target> the headers and the library of the toolchain's package.
function(_sushi_sycl_link_sycl_package target)
    if(TARGET IntelSYCL::SYCL_CXX)
        target_link_libraries(${target} PRIVATE IntelSYCL::SYCL_CXX)
    endif()
endfunction()
