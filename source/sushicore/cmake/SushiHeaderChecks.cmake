# SushiHeaderChecks.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# Opt-in standalone header-self-containment compilation checks. Each header under INCLUDE_ROOT
# compiles in its own generated translation unit only when the governing option is ON, keeping
# default development and consumer package builds free of hundreds of check compiles.

include_guard(GLOBAL)

# sushi_header_checks(TARGET <name> INCLUDE_ROOT <dir> [OPTION <var>] [EXCLUDE <relpath>...]
#                     [LINK <target>...] [DEFINITIONS <def>...] [COMPILE_OPTIONS <opt>...])
#   When OPTION is named and evaluates FALSE, does nothing. Otherwise globs *.hpp and *.h under
#   INCLUDE_ROOT (less EXCLUDE), generates one #include <header> translation unit per header and
#   creates OBJECT library <name> linked to LINK with DEFINITIONS and COMPILE_OPTIONS.
function(sushi_header_checks)
    cmake_parse_arguments(ARG "" "TARGET;INCLUDE_ROOT;OPTION"
        "EXCLUDE;LINK;DEFINITIONS;COMPILE_OPTIONS" ${ARGN})
    if(ARG_UNPARSED_ARGUMENTS)
        message(FATAL_ERROR
            "sushi_header_checks(): unexpected argument(s) '${ARG_UNPARSED_ARGUMENTS}'.")
    endif()
    if(NOT ARG_TARGET OR NOT ARG_INCLUDE_ROOT)
        message(FATAL_ERROR "sushi_header_checks(): TARGET and INCLUDE_ROOT are required.")
    endif()
    if(ARG_OPTION AND NOT ${ARG_OPTION})
        return()
    endif()

    file(GLOB_RECURSE headers CONFIGURE_DEPENDS RELATIVE "${ARG_INCLUDE_ROOT}"
        "${ARG_INCLUDE_ROOT}/*.hpp" "${ARG_INCLUDE_ROOT}/*.h")
    if(ARG_EXCLUDE)
        list(REMOVE_ITEM headers ${ARG_EXCLUDE})
    endif()
    if(NOT headers)
        return()
    endif()

    set(units "")
    foreach(header IN LISTS headers)
        string(MAKE_C_IDENTIFIER "${header}" unit_name)
        set(unit "${CMAKE_CURRENT_BINARY_DIR}/header_check/${unit_name}.cpp")
        file(CONFIGURE OUTPUT "${unit}" CONTENT "#include <${header}>\n" @ONLY)
        list(APPEND units "${unit}")
    endforeach()

    add_library(${ARG_TARGET} OBJECT ${units})
    if(ARG_LINK)
        target_link_libraries(${ARG_TARGET} PRIVATE ${ARG_LINK})
    endif()
    if(ARG_DEFINITIONS)
        target_compile_definitions(${ARG_TARGET} PRIVATE ${ARG_DEFINITIONS})
    endif()
    if(ARG_COMPILE_OPTIONS)
        target_compile_options(${ARG_TARGET} PRIVATE ${ARG_COMPILE_OPTIONS})
    endif()
    set_target_properties(${ARG_TARGET} PROPERTIES POSITION_INDEPENDENT_CODE ON)
endfunction()
