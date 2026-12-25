# IntelLlvm.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# What an intel-llvm build and a consumer of a library built with it both need. clang++ -fsycl has no
# CMake package, so add_sycl_to_target() does nothing and IntelSYCL::SYCL_CXX carries the SYCL
# headers.

if(NOT TARGET IntelSYCL::SYCL_CXX)
    add_library(IntelSYCL::SYCL_CXX INTERFACE IMPORTED GLOBAL)
    # <sycl/sycl.hpp> lies beside the compiler. -fsycl puts it on the search path; a unit without
    # -fsycl finds it through the target, whose include directories are system ones.
    get_filename_component(_sushi_sycl_bin "${CMAKE_CXX_COMPILER}" DIRECTORY)
    get_filename_component(_sushi_sycl_root "${_sushi_sycl_bin}" DIRECTORY)
    if(EXISTS "${_sushi_sycl_root}/include/sycl/sycl.hpp")
        set_property(TARGET IntelSYCL::SYCL_CXX APPEND PROPERTY
            INTERFACE_INCLUDE_DIRECTORIES "${_sushi_sycl_root}/include")
    endif()
    unset(_sushi_sycl_bin)
    unset(_sushi_sycl_root)
endif()

if(NOT COMMAND add_sycl_to_target)
    function(add_sycl_to_target)
    endfunction()
endif()
