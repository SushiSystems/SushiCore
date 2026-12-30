# CMakeLists.txt
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# One program under the build policy, the pinned ABI, the sanitizer target, the test-size step and
# the test support headers.
# Each probe line prints a variable a module sets, for the tests to read.

cmake_minimum_required(VERSION 3.29)
include(SushiBuild)
project(basic LANGUAGES CXX)

# BASIC_LLD stands in for a toolchain CMake knows no lld for, or one whose lld link fails.
if(BASIC_LLD STREQUAL "unknown")
    unset(CMAKE_CXX_USING_LINKER_LLD)
elseif(BASIC_LLD STREQUAL "broken")
    set(CMAKE_EXE_LINKER_FLAGS "-lsushi-no-such-library")
endif()

sushi_build_policy()
sushi_pin_abi()
sushi_sanitizers(basic)

if(NOT BASIC_SUITES)
    set(BASIC_SUITES suites_sized.cpp)
endif()
add_executable(probe probe.cpp)
target_link_libraries(probe PRIVATE basic_sanitizers)
sushi_check_test_sizes(probe SOURCES ${BASIC_SUITES})
sushi_test_support(probe)

string(CONCAT basic_compiler
    "compiler=${CMAKE_CXX_COMPILER_ID} simulates=${CMAKE_CXX_SIMULATE_ID} "
    "architecture=${CMAKE_CXX_COMPILER_ARCHITECTURE_ID}")
message(STATUS "sushi-probe ${basic_compiler}")
message(STATUS "sushi-probe CMAKE_LINKER_TYPE=${CMAKE_LINKER_TYPE}")
message(STATUS "sushi-probe CMAKE_MSVC_RUNTIME_LIBRARY=${CMAKE_MSVC_RUNTIME_LIBRARY}")
message(STATUS "sushi-probe CMAKE_MAP_IMPORTED_CONFIG_DEBUG=${CMAKE_MAP_IMPORTED_CONFIG_DEBUG}")

if(BASIC_UNITY)
    add_library(batched OBJECT probe.cpp suites_sized.cpp)
    sushi_unity_tests(batched SKIP suites_sized.cpp)
endif()
