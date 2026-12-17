# SushiSyclTarget.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# The SYCL policy of a target that compiles against SushiRuntime, in one place. On the intel-llvm
# toolchain a unit compiles for the device only when its target names it in DEVICE_SOURCES; every
# other unit compiles for the host alone, with the toolchain's SYCL headers on its include path.
# HOST_HEADERS grants the SYCL headers and host runtime import library without a -fsycl device link,
# for targets that only call pre-linked shared libraries. DEVICE_LINK attaches the device link
# options without compiling device sources, for shared tier libraries or executables linking static
# device archives.

include_guard(GLOBAL)
include("${CMAKE_CURRENT_LIST_DIR}/SushiSyclCompiler.cmake")

# Optional cache overrides shared by every repository that includes SushiBuild. Empty means follow
# SushiRuntime::gpu_offload.
set(SUSHI_SYCL_TARGETS "" CACHE STRING
    "Semicolon-separated SYCL AOT targets overriding SushiRuntime::gpu_offload. Empty follows runtime.")
set(SUSHI_SYCL_DEVICE_FLAGS "" CACHE STRING
    "Extra flags passed to the SYCL device compiler and linker.")

# Default ceiling on parallel split-module codegen jobs inside one SYCL link so concurrent
# build_gate edges do not spill to the page file on 16 GB hosts.
set(SUSHI_SYCL_BUILD_RESERVE_MB 1536)
set(SUSHI_SYCL_MEMORY_PER_LINK_JOB_MB 2048)
set(SUSHI_SYCL_DEFAULT_MAX_LINK_JOBS 4)

# _sushi_sycl_device_link_jobs(<out>)
#   Sets <out> to the device-code jobs one SYCL link runs at once: SUSHI_SYCL_DEVICE_LINK_JOBS when
#   set, else bounded by both half the logical cores (capped at SUSHI_SYCL_DEFAULT_MAX_LINK_JOBS)
#   and available physical memory above the reserve.
function(_sushi_sycl_device_link_jobs out)
    if(SUSHI_SYCL_DEVICE_LINK_JOBS)
        set(${out} ${SUSHI_SYCL_DEVICE_LINK_JOBS} PARENT_SCOPE)
        return()
    endif()
    cmake_host_system_information(RESULT memory_mb QUERY TOTAL_PHYSICAL_MEMORY)
    cmake_host_system_information(RESULT cores QUERY NUMBER_OF_LOGICAL_CORES)
    math(EXPR mem_jobs "(${memory_mb} - ${SUSHI_SYCL_BUILD_RESERVE_MB}) / ${SUSHI_SYCL_MEMORY_PER_LINK_JOB_MB}")
    math(EXPR core_jobs "${cores} / 2")
    if(core_jobs GREATER SUSHI_SYCL_DEFAULT_MAX_LINK_JOBS)
        set(core_jobs ${SUSHI_SYCL_DEFAULT_MAX_LINK_JOBS})
    endif()
    set(jobs ${mem_jobs})
    if(core_jobs LESS jobs)
        set(jobs ${core_jobs})
    endif()
    if(jobs LESS 1)
        set(jobs 1)
    endif()
    set(${out} ${jobs} PARENT_SCOPE)
endfunction()

# sushi_sycl_device_options(<out_compile> <out_link>)
#   Sets <out_compile> to the options a device unit compiles with on intel-llvm and <out_link> to
#   the options a SYCL link takes: -fsycl, the device targets (SUSHI_SYCL_TARGETS or else
#   SushiRuntime::gpu_offload), -O3 device optimisation in every build type, SUSHI_SYCL_DEVICE_FLAGS
#   and bounded -fsycl-max-parallel-link-jobs.
function(sushi_sycl_device_options out_compile out_link)
    set(compile -fsycl)
    set(link -fsycl)
    set(resolved_targets "")
    if(SUSHI_SYCL_TARGETS)
        string(REPLACE ";" "," target_list "${SUSHI_SYCL_TARGETS}")
        list(APPEND compile "-fsycl-targets=${target_list}")
        list(APPEND link "-fsycl-targets=${target_list}")
        set(resolved_targets "${target_list}")
    elseif(TARGET SushiRuntime::gpu_offload)
        get_target_property(runtime_compile SushiRuntime::gpu_offload INTERFACE_COMPILE_OPTIONS)
        get_target_property(runtime_link SushiRuntime::gpu_offload INTERFACE_LINK_OPTIONS)
        if(runtime_compile)
            list(APPEND compile ${runtime_compile})
            set(resolved_targets "${runtime_compile}")
        endif()
        if(runtime_link)
            list(APPEND link ${runtime_link})
        endif()
    endif()
    list(APPEND compile "SHELL:-Xarch_device -O3")
    list(APPEND link -O3)
    if(SUSHI_SYCL_DEVICE_FLAGS)
        list(APPEND compile ${SUSHI_SYCL_DEVICE_FLAGS})
        list(APPEND link ${SUSHI_SYCL_DEVICE_FLAGS})
    endif()
    _sushi_sycl_device_link_jobs(jobs)
    if(jobs GREATER 1)
        list(APPEND link "-fsycl-max-parallel-link-jobs=${jobs}")
    endif()
    # On Windows, AMD offload rejects -fuse-ld=lld-link; -fuse-ld=lld serves both host and device.
    if(WIN32 AND resolved_targets MATCHES "amdgcn|amd_gpu_")
        list(APPEND link "-fuse-ld=lld")
    endif()
    set(${out_compile} "${compile}" PARENT_SCOPE)
    set(${out_link} "${link}" PARENT_SCOPE)
endfunction()

# sushi_sycl_source_options(<out> <option>...)
#   Sets <out> to <option>... in the form a source file's COMPILE_OPTIONS takes. That property does
#   not expand a SHELL: group the way a target's options do, and hands it to the compiler as one
#   word, so each group becomes its own words here.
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

# _sushi_sycl_apply_host_headers(<target> <scope>)
#   Adds the SYCL system include directory, warning suppression and host SYCL runtime import library
#   to <target> without enabling device compilation or device linking.
function(_sushi_sycl_apply_host_headers target scope)
    sushi_sycl_include_dir(include_dir)
    if("${include_dir}" STREQUAL "")
        message(FATAL_ERROR
            "sushi_sycl_target(${target}): no sycl/sycl.hpp beside ${CMAKE_CXX_COMPILER}, so a unit "
            "compiled for the host alone cannot find the SYCL headers.")
    endif()
    target_include_directories(${target} SYSTEM ${scope} "$<BUILD_INTERFACE:${include_dir}>")
    target_compile_definitions(${target} ${scope} SYCL_DISABLE_FSYCL_SYCLHPP_WARNING)
    get_target_property(type ${target} TYPE)
    if(NOT type STREQUAL "INTERFACE_LIBRARY" AND NOT type STREQUAL "OBJECT_LIBRARY")
        sushi_sycl_host_runtime_lib(host_lib)
        if(host_lib)
            target_link_libraries(${target} PRIVATE "${host_lib}")
        endif()
    endif()
endfunction()

# sushi_sycl_target(<target> [DEVICE_SOURCES <source>...] [HOST_HEADERS] [DEVICE_LINK] [HOST_ONLY])
#   Applies the SYCL policy to <target>. On intel-llvm:
#     - with HOST_HEADERS: no unit compiles for the device and the target takes no -fsycl link
#       options; it gets the SYCL headers and host SYCL runtime import library only.
#     - with DEVICE_LINK (or legacy HOST_ONLY): no unit compiles for the device, every unit gets
#       the SYCL headers, and the link takes the device options to pull device images from linked
#       static archives or object libraries.
#     - with DEVICE_SOURCES: only those sources compile for the device, every other unit compiles
#       for the host with SYCL headers, and the target links with the device options.
#     - with none of the above: every unit compiles for the device and links with the device options.
function(sushi_sycl_target target)
    cmake_parse_arguments(ARG "HOST_ONLY;HOST_HEADERS;DEVICE_LINK" "" "DEVICE_SOURCES" ${ARGN})
    if(ARG_UNPARSED_ARGUMENTS)
        message(FATAL_ERROR
            "sushi_sycl_target(${target}): unexpected argument(s) '${ARG_UNPARSED_ARGUMENTS}'.")
    endif()
    set(mode_count 0)
    foreach(flag IN ITEMS ARG_HOST_ONLY ARG_HOST_HEADERS ARG_DEVICE_LINK)
        if(${flag})
            math(EXPR mode_count "${mode_count} + 1")
        endif()
    endforeach()
    if(mode_count GREATER 1 OR (mode_count GREATER 0 AND ARG_DEVICE_SOURCES))
        message(FATAL_ERROR
            "sushi_sycl_target(${target}): HOST_HEADERS, DEVICE_LINK, HOST_ONLY and DEVICE_SOURCES "
            "exclude each other.")
    endif()
    if(NOT TARGET ${target})
        message(FATAL_ERROR "sushi_sycl_target(${target}): no target of that name exists.")
    endif()

    if(NOT SushiRuntime_SYCL_TOOLCHAIN STREQUAL "intel-llvm")
        if(NOT COMMAND add_sycl_to_target)
            message(FATAL_ERROR
                "sushi_sycl_target(${target}): no SYCL toolchain is loaded; find the SushiRuntime "
                "package before applying the SYCL policy.")
        endif()
        if(ARG_DEVICE_SOURCES)
            add_sycl_to_target(TARGET ${target} SOURCES ${ARG_DEVICE_SOURCES})
        elseif(NOT ARG_HOST_HEADERS)
            add_sycl_to_target(TARGET ${target})
        endif()
        return()
    endif()

    if(ARG_HOST_HEADERS)
        _sushi_sycl_apply_host_headers(${target} PRIVATE)
        return()
    endif()

    sushi_sycl_device_options(device_compile device_link)
    get_target_property(type ${target} TYPE)
    if(type STREQUAL "STATIC_LIBRARY" OR type STREQUAL "OBJECT_LIBRARY")
        set(link_scope INTERFACE)
    else()
        set(link_scope PRIVATE)
    endif()

    if(NOT ARG_DEVICE_SOURCES AND NOT ARG_HOST_ONLY AND NOT ARG_DEVICE_LINK)
        target_compile_options(${target} PRIVATE ${device_compile})
        target_link_options(${target} ${link_scope} ${device_link})
        return()
    endif()

    _sushi_sycl_apply_host_headers(${target} PRIVATE)

    if(ARG_DEVICE_SOURCES)
        sushi_sycl_source_options(source_options ${device_compile})
        set_property(SOURCE ${ARG_DEVICE_SOURCES} TARGET_DIRECTORY ${target}
            APPEND PROPERTY COMPILE_OPTIONS ${source_options})
    endif()
    target_link_options(${target} ${link_scope} ${device_link})
endfunction()
