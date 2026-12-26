# IntelLlvm.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# What an intel-llvm build and a consumer of a library built with it both need. clang++ -fsycl has no
# CMake package, so add_sycl_to_target() does nothing and IntelSYCL::SYCL_CXX carries the SYCL
# headers and the SYCL library.

if(NOT TARGET IntelSYCL::SYCL_CXX)
    add_library(IntelSYCL::SYCL_CXX INTERFACE IMPORTED GLOBAL)
    # Both lie beside the compiler. -fsycl puts them on the search paths; a unit and a link without
    # -fsycl find them through the target, whose include directories are system ones.
    get_filename_component(_sushi_sycl_bin "${CMAKE_CXX_COMPILER}" REALPATH)
    get_filename_component(_sushi_sycl_bin "${_sushi_sycl_bin}" DIRECTORY)
    get_filename_component(_sushi_sycl_root "${_sushi_sycl_bin}" DIRECTORY)
    if(EXISTS "${_sushi_sycl_root}/include/sycl/sycl.hpp")
        set_property(TARGET IntelSYCL::SYCL_CXX PROPERTY
            INTERFACE_INCLUDE_DIRECTORIES "${_sushi_sycl_root}/include")
        set_property(TARGET IntelSYCL::SYCL_CXX PROPERTY
            INTERFACE_COMPILE_DEFINITIONS SYCL_DISABLE_FSYCL_SYCLHPP_WARNING)
    endif()
    # The C runtime comes first, so a shared library takes its DllMain from there, not from sycl.lib.
    if(WIN32)
        set(_sushi_sycl_before msvcrt)
        set(_sushi_sycl_library "${_sushi_sycl_root}/lib/sycl.lib")
    else()
        set(_sushi_sycl_before "")
        set(_sushi_sycl_library "${_sushi_sycl_root}/lib/libsycl.so")
    endif()
    if(EXISTS "${_sushi_sycl_library}")
        set_property(TARGET IntelSYCL::SYCL_CXX PROPERTY
            INTERFACE_LINK_LIBRARIES ${_sushi_sycl_before} "${_sushi_sycl_library}")
    endif()
    unset(_sushi_sycl_bin)
    unset(_sushi_sycl_root)
    unset(_sushi_sycl_before)
    unset(_sushi_sycl_library)
endif()

if(NOT COMMAND add_sycl_to_target)
    function(add_sycl_to_target)
    endfunction()
endif()
