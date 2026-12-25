# AdaptiveCpp.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# What an adaptivecpp build and a consumer of a library built with it both need. AdaptiveCpp's
# package provides add_sycl_to_target(); the acpp driver finds the headers and the library, so
# IntelSYCL::SYCL_CXX is empty.

# A consumer compiles its kernels for the devices the library was built for, unless it names some.
# The package reads the variable when it is found and keeps it in the cache;
# SUSHI_ACPP_WRITTEN_TARGETS tells a list a configure wrote from one the caller states.
if(SUSHI_SYCL_PACKAGE_DEVICES AND NOT SUSHI_SYCL_TARGETS AND NOT DEFINED ENV{ACPP_TARGETS}
   AND ("${ACPP_TARGETS}" STREQUAL ""
        OR "${ACPP_TARGETS}" STREQUAL "${SUSHI_ACPP_WRITTEN_TARGETS}"))
    set(ACPP_TARGETS "${SUSHI_SYCL_PACKAGE_DEVICES}" CACHE STRING "AdaptiveCpp targets" FORCE)
    set(SUSHI_ACPP_WRITTEN_TARGETS "${SUSHI_SYCL_PACKAGE_DEVICES}" CACHE INTERNAL
        "The ACPP_TARGETS the last configure wrote")
endif()
find_package(AdaptiveCpp REQUIRED)
if(NOT TARGET IntelSYCL::SYCL_CXX)
    add_library(IntelSYCL::SYCL_CXX INTERFACE IMPORTED GLOBAL)
endif()
