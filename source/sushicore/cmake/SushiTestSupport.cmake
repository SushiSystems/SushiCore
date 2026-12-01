# SushiTestSupport.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# The headers the sushicore package ships for C++ tests, such as tolerance.hpp, put on a test
# program's include path from the package, so no repository holds a copy.

include_guard(GLOBAL)

# sushi_test_support(<target>)
#   Adds the package's test support folder, sushicore/tools/testing/support, to the PRIVATE include
#   directories of <target>, so its sources write #include "tolerance.hpp".
function(sushi_test_support target)
    if(ARGN)
        message(FATAL_ERROR "sushi_test_support(${target}): unexpected argument(s) '${ARGN}'.")
    endif()
    if(NOT TARGET ${target})
        message(FATAL_ERROR "sushi_test_support(${target}): no target of that name exists.")
    endif()
    get_filename_component(support "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/../tools/testing/support" ABSOLUTE)
    target_include_directories(${target} PRIVATE "${support}")
endfunction()
