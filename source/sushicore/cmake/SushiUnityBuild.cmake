# SushiUnityBuild.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# Batches pure-host test translation units into CMake unity groups while keeping device sources
# (whose memory peak grows with batch size) out of batches.

include_guard(GLOBAL)

# sushi_unity_tests(<target> [BATCH_SIZE <n>] [SKIP <source>...])
#   Enables UNITY_BUILD on <target> with a default batch size of 8 and marks every source in SKIP
#   (typically DEVICE_SOURCES) with SKIP_UNITY_BUILD_INCLUSION ON.
function(sushi_unity_tests target)
    cmake_parse_arguments(ARG "" "BATCH_SIZE" "SKIP" ${ARGN})
    if(ARG_UNPARSED_ARGUMENTS)
        message(FATAL_ERROR
            "sushi_unity_tests(${target}): unexpected argument(s) '${ARG_UNPARSED_ARGUMENTS}'.")
    endif()
    if(NOT TARGET ${target})
        message(FATAL_ERROR "sushi_unity_tests(${target}): no target of that name exists.")
    endif()
    if(NOT ARG_BATCH_SIZE)
        set(ARG_BATCH_SIZE 8)
    endif()
    set_target_properties(${target} PROPERTIES
        UNITY_BUILD ON
        UNITY_BUILD_BATCH_SIZE ${ARG_BATCH_SIZE})
    if(ARG_SKIP)
        set_source_files_properties(${ARG_SKIP}
            TARGET_DIRECTORY ${target}
            PROPERTIES SKIP_UNITY_BUILD_INCLUSION ON)
    endif()
endfunction()
