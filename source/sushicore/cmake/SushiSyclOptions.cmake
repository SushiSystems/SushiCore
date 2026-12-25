# SushiSyclOptions.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# The two forms compile and link options come in: those an interface target carries, and the words a
# source file or a custom command takes. The SYCL target policy and the toolchains read both.

include_guard(GLOBAL)

# sushi_sycl_source_options(<out> <option>...)
#   Sets <out> to <option>... in the form a source file's COMPILE_OPTIONS or a custom command takes.
#   Neither expands a SHELL: group the way a target's options do, and each hands it to the compiler
#   as one word, so each group becomes its own words here.
function(sushi_sycl_source_options out)
    set(options "")
    foreach(option IN LISTS ARGN)
        if(option MATCHES "^SHELL:(.*)$")
            separate_arguments(group NATIVE_COMMAND "${CMAKE_MATCH_1}")
            list(APPEND options ${group})
        else()
            list(APPEND options "${option}")
        endif()
    endforeach()
    set(${out} "${options}" PARENT_SCOPE)
endfunction()

# _sushi_sycl_interface_options(<target> <out_compile> <out_link>)
#   Sets the two to the interface options of <target>, empty where it has none.
function(_sushi_sycl_interface_options target out_compile out_link)
    get_target_property(compile ${target} INTERFACE_COMPILE_OPTIONS)
    get_target_property(link ${target} INTERFACE_LINK_OPTIONS)
    foreach(kind IN ITEMS compile link)
        if(NOT ${kind})
            set(${kind} "")
        endif()
        set(${out_${kind}} "${${kind}}" PARENT_SCOPE)
    endforeach()
endfunction()
