# SushiVcpkgRuntime.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# Disables vcpkg's per-target applocal post-build hook (which races on shared output folders and
# copies Debug DLLs into Release-CRT Debug trees) and deploys release vcpkg runtime DLLs once per
# output target via a stamp file.

include_guard(GLOBAL)

# sushi_vcpkg_disable_applocal()
#   Call before project() so vcpkg's toolchain reads VCPKG_APPLOCAL_DEPS OFF and attaches no
#   per-executable POST_BUILD scanner.
function(sushi_vcpkg_disable_applocal)
    if(ARGN)
        message(FATAL_ERROR "sushi_vcpkg_disable_applocal(): takes no argument; got '${ARGN}'.")
    endif()
    set(VCPKG_APPLOCAL_DEPS OFF PARENT_SCOPE)
endfunction()

# _sushi_vcpkg_collect_binaries(<directory> <out>)
#   Appends every non-excluded executable, shared library and module library under <directory>
#   (plus targets naming a requesting target in SUSHI_BUILT_BY) to <out>.
function(_sushi_vcpkg_collect_binaries directory out)
    set(found ${${out}})
    get_property(targets DIRECTORY "${directory}" PROPERTY BUILDSYSTEM_TARGETS)
    foreach(target IN LISTS targets)
        get_target_property(type ${target} TYPE)
        get_target_property(excluded ${target} EXCLUDE_FROM_ALL)
        get_target_property(built_by ${target} SUSHI_BUILT_BY)
        if(type MATCHES "^(EXECUTABLE|SHARED_LIBRARY|MODULE_LIBRARY)$"
                AND (NOT excluded OR built_by))
            list(APPEND found ${target})
        endif()
    endforeach()
    get_property(subdirectories DIRECTORY "${directory}" PROPERTY SUBDIRECTORIES)
    foreach(subdirectory IN LISTS subdirectories)
        _sushi_vcpkg_collect_binaries("${subdirectory}" found)
    endforeach()
    set(${out} ${found} PARENT_SCOPE)
endfunction()

# sushi_vcpkg_deploy_runtime([ROOT <dir>])
#   Called once at the end of root CMakeLists.txt on Windows. Emits one stamped release-bin
#   z-applocal step per binary target, running only when that binary relinks.
function(sushi_vcpkg_deploy_runtime)
    cmake_parse_arguments(ARG "" "ROOT" "" ${ARGN})
    if(ARG_UNPARSED_ARGUMENTS)
        message(FATAL_ERROR
            "sushi_vcpkg_deploy_runtime(): unexpected argument(s) '${ARG_UNPARSED_ARGUMENTS}'.")
    endif()
    if(NOT WIN32 OR NOT Z_VCPKG_EXECUTABLE OR NOT DEFINED _VCPKG_INSTALLED_DIR)
        return()
    endif()
    if(NOT ARG_ROOT)
        set(ARG_ROOT "${CMAKE_SOURCE_DIR}")
    endif()
    set(binaries "")
    _sushi_vcpkg_collect_binaries("${ARG_ROOT}" binaries)
    set(bin_dir "${_VCPKG_INSTALLED_DIR}/${VCPKG_TARGET_TRIPLET}/bin")
    foreach(binary IN LISTS binaries)
        set(stamp "${CMAKE_BINARY_DIR}/vcpkg_runtime/${binary}.stamp")
        add_custom_command(OUTPUT "${stamp}"
            COMMAND "${Z_VCPKG_EXECUTABLE}" z-applocal
                "--target-binary=$<TARGET_FILE:${binary}>" "--installed-bin-dir=${bin_dir}"
            COMMAND "${CMAKE_COMMAND}" -E touch "${stamp}"
            DEPENDS ${binary} "$<TARGET_FILE:${binary}>"
            VERBATIM)
        get_target_property(built_by ${binary} SUSHI_BUILT_BY)
        if(built_by)
            add_custom_target(sushi_deploy_vcpkg_${binary} DEPENDS "${stamp}")
            add_dependencies(${built_by} sushi_deploy_vcpkg_${binary})
        else()
            add_custom_target(sushi_deploy_vcpkg_${binary} ALL DEPENDS "${stamp}")
        endif()
    endforeach()
endfunction()
