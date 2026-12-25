# OneApi.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# What a oneapi build and a consumer of a library built with it both need. Intel's package provides
# add_sycl_to_target() and IntelSYCL::SYCL_CXX.

if(NOT TARGET IntelSYCL::SYCL_CXX)
    find_package(IntelSYCL REQUIRED)
endif()
if(NOT TARGET IntelSYCL::SYCL_CXX)
    message(FATAL_ERROR "find_package(IntelSYCL) did not define IntelSYCL::SYCL_CXX")
endif()
# An imported target is visible only in the folder that created it, and the subdirectories of a
# project link it and call add_sycl_to_target() from their own.
set_target_properties(IntelSYCL::SYCL_CXX PROPERTIES IMPORTED_GLOBAL TRUE)
