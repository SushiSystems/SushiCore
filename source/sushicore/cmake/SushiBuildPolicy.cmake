# SushiBuildPolicy.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# The build policy every Sushi C++ tree takes, with no option to leave it: lld as the linker where
# the toolchain links with it, a compile_commands.json in the tree, and line tables only as the
# debug information of Debug.

include_guard(GLOBAL)
include("${CMAKE_CURRENT_LIST_DIR}/SushiSyclCompiler.cmake")

# sushi_links_with_lld(<out>)
#   Sets <out> to TRUE when CMake knows lld for every enabled C and C++ compiler and each of
#   them links a program with it.
function(sushi_links_with_lld out)
    set(${out} FALSE PARENT_SCOPE)
    get_property(enabled GLOBAL PROPERTY ENABLED_LANGUAGES)
    set(CMAKE_LINKER_TYPE LLD)
    include(CheckSourceCompiles)
    foreach(language IN ITEMS C CXX)
        if(NOT language IN_LIST enabled)
            continue()
        endif()
        if(NOT DEFINED CMAKE_${language}_USING_LINKER_LLD)
            return()
        endif()
        check_source_compiles(${language} "int main(void) { return 0; }"
            SUSHI_${language}_LINKS_WITH_LLD)
        if(NOT SUSHI_${language}_LINKS_WITH_LLD)
            return()
        endif()
    endforeach()
    set(${out} TRUE PARENT_SCOPE)
endfunction()

# sushi_build_gate(<out>)
#   Sets <out> to the launcher that runs a whole command when the memory it needs is free, or to
#   nothing in a tree whose CMAKE_CXX_COMPILER_LAUNCHER is another one. A driver that starts several
#   compilers for one source, such as sushisycl++, goes behind it, not in front.
function(sushi_build_gate out)
    set(gate "")
    if("${CMAKE_CXX_COMPILER_LAUNCHER}" MATCHES "/build_gate\\.py;")
        set(gate "${CMAKE_CXX_COMPILER_LAUNCHER}")
    endif()
    set(${out} "${gate}" PARENT_SCOPE)
endfunction()

# sushi_build_policy()
#   Called once after project(), before the first target, in the directory whose targets it covers;
#   its subdirectories inherit it.
#
#   CMAKE_LINKER_TYPE LLD links with lld: ld.lld for a GNU-style driver and lld-link for an
#   MSVC-style one. lld links in parallel where ld.bfd and link.exe do not. A toolchain CMake
#   knows no lld for, or whose link with it fails, keeps its own linker and says so. CMake reads
#   CMAKE_LINKER_TYPE from 3.29, so an older CMake stops the configure.
#
#   Debug host code keeps line tables only: a stack trace gets its files and lines at a fraction of
#   full debug information's compile memory, object size and link time. CMake states -g for Debug
#   and the later -gline-tables-only overrides it. A SYCL compiler takes the flag through
#   -Xarch_host, since its device pass rejects it. RelWithDebInfo keeps full debug information, and
#   an MSVC-style frontend keeps what CMake states.
function(sushi_build_policy)
    if(ARGN)
        message(FATAL_ERROR "sushi_build_policy(): it takes no argument; got '${ARGN}'.")
    endif()
    if(NOT DEFINED PROJECT_NAME)
        message(FATAL_ERROR "sushi_build_policy(): call it after project(); no project is declared.")
    endif()
    if(CMAKE_VERSION VERSION_LESS 3.29)
        message(FATAL_ERROR
            "sushi_build_policy(): linking with lld through CMAKE_LINKER_TYPE needs CMake 3.29 or "
            "later; this configure runs CMake ${CMAKE_VERSION}. Install a newer CMake.")
    endif()

    sushi_links_with_lld(links_with_lld)
    if(links_with_lld)
        set(CMAKE_LINKER_TYPE LLD PARENT_SCOPE)
    else()
        message(STATUS
            "sushi_build_policy(): this toolchain cannot link with lld; using its own linker.")
    endif()
    set(CMAKE_EXPORT_COMPILE_COMMANDS ON PARENT_SCOPE)

    if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|IntelLLVM"
            AND NOT CMAKE_CXX_COMPILER_FRONTEND_VARIANT STREQUAL "MSVC")
        sushi_host_flags(line_tables -gline-tables-only)
        add_compile_options("$<$<AND:$<CONFIG:Debug>,$<COMPILE_LANGUAGE:CXX>>:${line_tables}>")
    endif()
endfunction()
