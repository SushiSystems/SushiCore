# SushiBuildGate.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# The memory gate of a build, for a program that starts compilers itself. The launchers of a tree
# put one compiler behind the gate; such a program goes behind it as a whole.

include_guard(GLOBAL)

set(SUSHI_BUILD_GATE "" CACHE STRING
    "The compiler launcher that is the memory gate, which build_admission of SushiCore writes")
mark_as_advanced(SUSHI_BUILD_GATE)

# sushi_build_gate(<out> [CACHE_OPTION <option>])
#   Sets <out> to the launcher that starts a command when the memory it needs is free, or to nothing
#   where the gate is not the CMAKE_CXX_COMPILER_LAUNCHER of the tree. A compiler cache reads no line
#   of a program that starts compilers, so the gate hands it the cache of the tree by <option>.
function(sushi_build_gate out)
    cmake_parse_arguments(ARG "" "CACHE_OPTION" "" ${ARGN})
    set(gate "")
    if(SUSHI_BUILD_GATE AND "${CMAKE_CXX_COMPILER_LAUNCHER}" STREQUAL "${SUSHI_BUILD_GATE}")
        set(gate "${SUSHI_BUILD_GATE}")
        list(FIND gate "--cache" cache_at)
        if(ARG_CACHE_OPTION AND NOT cache_at EQUAL -1)
            list(INSERT gate ${cache_at} --cache-option "${ARG_CACHE_OPTION}")
        endif()
    endif()
    set(${out} "${gate}" PARENT_SCOPE)
endfunction()
