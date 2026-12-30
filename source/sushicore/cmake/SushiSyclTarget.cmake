# SushiSyclTarget.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# The SYCL policy of a target, in one place. A unit compiles for the devices only when its target
# names it in DEVICE_SOURCES; every other unit compiles for the host alone and finds the SYCL
# headers. HOST_HEADERS is for a target that only calls shared libraries whose device code is
# linked, DEVICE_LINK for one that links static archives of device code. A shared library made of
# static modules takes sushi_sycl_link_device_objects(), which links the device code of each module
# once, on its own. How a toolchain does each is in its file (SushiSyclToolchains.cmake).

include_guard(GLOBAL)
include("${CMAKE_CURRENT_LIST_DIR}/SushiSyclCompiler.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/SushiSyclOptions.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/SushiSyclToolchains.cmake")

# Optional cache overrides shared by every repository that includes SushiBuild. Empty means follow
# the packages the build found.
set(SUSHI_SYCL_TARGETS "" CACHE STRING
    "Semicolon-separated devices to compile kernels for: cpu, spir64, nvidia_gpu_sm_86, amd_gpu_gfx1036. Empty follows the packages.")
set(SUSHI_SYCL_DEVICE_FLAGS "" CACHE STRING
    "Extra flags passed to the SYCL device compiler and linker.")
set(SUSHI_SYCL_DEVICE_LINK_FLAGS "" CACHE STRING
    "Extra flags passed to the SYCL device linker alone.")

# sushi_sycl_device_options(<out_compile> <out_link>)
#   Sets <out_compile> to the options a device unit compiles with and <out_link> to those a device
#   link takes, for the devices of SUSHI_SYCL_TARGETS or else of the packages. Both are empty on a
#   toolchain whose add_sycl_to_target() gives a unit everything.
function(sushi_sycl_device_options out_compile out_link)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_options(compile link)
    set(${out_compile} "${compile}" PARENT_SCOPE)
    set(${out_link} "${link}" PARENT_SCOPE)
endfunction()

# sushi_sycl_per_source(<out>)
#   Sets <out> to TRUE when one source of a target can take the device pass, so the others compile
#   for the host alone and can share a precompiled header.
function(sushi_sycl_per_source out)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_per_source(answer)
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

# sushi_sycl_precompiles_kernels(<out>)
#   Sets <out> to TRUE when the DEVICE_SOURCES of a target can read the header another target
#   precompiles. That one then has to compile every unit for the devices.
function(sushi_sycl_precompiles_kernels out)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_precompiles_kernels(answer)
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

# sushi_sycl_takes_driver_options(<out>)
#   Sets <out> to TRUE when the compiler takes the options of DPC++'s driver, such as -fsycl-targets
#   and -Xsycl-target-backend.
function(sushi_sycl_takes_driver_options out)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_takes_driver_options(answer)
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

# sushi_sycl_names_cuda_arch(<out>)
#   Sets <out> to TRUE when a device pass for an NVIDIA GPU defines __SYCL_CUDA_ARCH__, 860 for
#   sm_86. Without it a kernel that chooses its instructions by the macro has the same body in every
#   image, whatever card the image is for.
function(sushi_sycl_names_cuda_arch out)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_names_cuda_arch(answer)
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

# sushi_sycl_takes_device(<out> <device>)
#   Sets <out> to TRUE when the toolchain can compile for <device>, as sushi_sycl_publish_devices()
#   names it. A card newer than the compiler is refused where no older code runs on it.
function(sushi_sycl_takes_device out device)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_takes_device(answer "${device}")
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

# sushi_sycl_brings_gpu_tools(<out> <device>)
#   Sets <out> to TRUE when the toolchain compiles for <device> with tools `setup` fetches for it, so
#   a build looks for no toolkit of the GPU's maker. It does not check that they are there. <device>
#   may be the prefix the names of a maker's devices start with, such as nvidia_gpu_sm_.
function(sushi_sycl_brings_gpu_tools out device)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_brings_gpu_tools(answer "${device}")
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

# sushi_sycl_portable_devices(<out> [<tuned device>...])
#   Sets <out> to the devices that reach the GPUs of machines nobody has seen: every GPU the toolchain
#   supports is served by one of them or by one of the tuned devices, which a project compiles for
#   beside them. A device a tuned one already serves is left out.
function(sushi_sycl_portable_devices out)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_portable_devices(devices ${ARGN})
    if(ARGN)
        list(REMOVE_ITEM devices ${ARGN})
    endif()
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

# sushi_sycl_spell_devices(<out> <device>...)
#   Sets <out> to the devices as the toolchain compiles for them, which can be fewer than were named.
function(sushi_sycl_spell_devices out)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_spell_devices(devices ${ARGN})
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

# sushi_sycl_publish_devices(<out> <interface target> DEVICES <device>... [OPTIONS <option>...]
#                            [BUILD_OPTIONS <option>...] [PRECISE_FP32])
#   Has kernels compile for the devices from here on, and sets <out> to them as the toolchain writes
#   them. A device is `cpu`, `spir64` (an Intel GPU, and any other that takes SPIR-V),
#   `nvidia_gpu_sm_<n>`, `amd_gpu_gfx<n>`, or a name of the toolchain's own.
#
#   A toolchain with DPC++'s driver writes them on <interface target> as options, for this tree and
#   for the consumers that link it: OPTIONS are the driver options the devices need, BUILD_OPTIONS
#   those that name a path of this machine, and PRECISE_FP32 keeps the division and the square root
#   of an ahead-of-time device correctly rounded. The other toolchains read a variable of theirs.
function(sushi_sycl_publish_devices out target)
    cmake_parse_arguments(PARSE_ARGV 2 ARG "PRECISE_FP32" "" "DEVICES;OPTIONS;BUILD_OPTIONS")
    if(ARG_UNPARSED_ARGUMENTS OR NOT ARG_DEVICES)
        message(FATAL_ERROR
            "sushi_sycl_publish_devices(${target}): DEVICES is required and "
            "'${ARG_UNPARSED_ARGUMENTS}' is not an argument.")
    endif()
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_publish_devices(devices ${target}
        "${ARG_DEVICES}" "${ARG_OPTIONS}" "${ARG_BUILD_OPTIONS}" "${ARG_PRECISE_FP32}")
    set_property(GLOBAL PROPERTY SUSHI_SYCL_DEVICES_OF "${target}")
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

# sushi_sycl_runtime_files(<out_patterns> <out_optional> <out_folder>)
#   Sets <out_folder> to the folder of the toolchain's runtime libraries, <out_patterns> to the file
#   name patterns of those a program needs beside it on Windows, and <out_optional> to the names,
#   without an extension, of those a program opens only when they are there.
function(sushi_sycl_runtime_files out_patterns out_optional out_folder)
    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_runtime(patterns optional folder)
    set(${out_patterns} "${patterns}" PARENT_SCOPE)
    set(${out_optional} "${optional}" PARENT_SCOPE)
    set(${out_folder} "${folder}" PARENT_SCOPE)
endfunction()

# sushi_sycl_target(<target> [DEVICE_SOURCES <source>... [PRECOMPILED_FROM <donor>]] [HOST_HEADERS]
#                   [DEVICE_LINK] [HOST_ONLY] [OPTIONS_OF <interface target>])
#   Applies the SYCL policy to <target>:
#     - with HOST_HEADERS: no unit compiles for the devices and nothing links device code; the
#       target gets the SYCL headers and the SYCL library only.
#     - with DEVICE_LINK (or legacy HOST_ONLY): no unit compiles for the devices, and the link takes
#       the device code of the static archives and object libraries it links.
#     - with DEVICE_SOURCES: only those sources compile for the devices. They read the header <donor>
#       precompiles where sushi_sycl_precompiles_kernels() answers TRUE; elsewhere <donor> is ignored.
#     - with none of the above: every unit compiles for the devices.
#   On a toolchain that gives the device pass to whole targets alone, every mode but HOST_HEADERS
#   compiles every unit for the devices. OPTIONS_OF names a target whose interface options replace
#   those of sushi_sycl_device_options() on a compiler with DPC++'s driver; another compiler keeps
#   its own, since the options of that driver mean nothing to it.
function(sushi_sycl_target target)
    cmake_parse_arguments(ARG "HOST_ONLY;HOST_HEADERS;DEVICE_LINK" "OPTIONS_OF;PRECOMPILED_FROM"
        "DEVICE_SOURCES" ${ARGN})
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
    if(ARG_PRECOMPILED_FROM AND NOT ARG_DEVICE_SOURCES)
        message(FATAL_ERROR
            "sushi_sycl_target(${target}): PRECOMPILED_FROM needs DEVICE_SOURCES.")
    endif()
    if(NOT TARGET ${target})
        message(FATAL_ERROR "sushi_sycl_target(${target}): no target of that name exists.")
    endif()

    _sushi_sycl_check_sources(${target} "${ARG_DEVICE_SOURCES}")

    sushi_sycl_require_toolchain()
    if(ARG_HOST_HEADERS)
        sushi_sycl_toolchain_host(${target})
        return()
    endif()

    sushi_sycl_toolchain_takes_driver_options(driver_options)
    if(ARG_OPTIONS_OF AND driver_options)
        _sushi_sycl_interface_options(${ARG_OPTIONS_OF} compile link)
    else()
        sushi_sycl_toolchain_options(compile link)
    endif()
    set(host_units OFF)
    sushi_sycl_toolchain_per_source(per_source)
    if(per_source AND (ARG_DEVICE_SOURCES OR ARG_DEVICE_LINK OR ARG_HOST_ONLY))
        set(host_units ON)
        sushi_sycl_toolchain_host(${target})
    endif()
    if(ARG_DEVICE_SOURCES OR NOT host_units)
        set(header "")
        sushi_sycl_toolchain_precompiles_kernels(precompiles)
        if(ARG_PRECOMPILED_FROM AND precompiles)
            set(header PRECOMPILED_FROM ${ARG_PRECOMPILED_FROM})
        endif()
        sushi_sycl_toolchain_compile(${target} "${ARG_DEVICE_SOURCES}" "${compile}" ${header})
    endif()
    _sushi_sycl_link_device_code(${target} "${link}")
endfunction()

# _sushi_sycl_check_sources(<target> <sources>)
#   Stops when one of <sources> is no source of <target>. CMake would set its options and compile
#   the unit that was meant without them.
function(_sushi_sycl_check_sources target sources)
    get_target_property(folder ${target} SOURCE_DIR)
    get_target_property(listed ${target} SOURCES)
    if("${listed}" MATCHES "[$]<")
        return()
    endif()
    list(TRANSFORM listed REPLACE "^([^/:]+(/.*)?)$" "${folder}/\\1")
    foreach(source IN LISTS sources)
        cmake_path(ABSOLUTE_PATH source BASE_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
            OUTPUT_VARIABLE path)
        if(NOT source IN_LIST listed AND NOT path IN_LIST listed)
            message(FATAL_ERROR
                "sushi_sycl_target(${target}): DEVICE_SOURCES names '${source}', which is no source "
                "of ${target}. List it under the target's sources as well.")
        endif()
    endforeach()
endfunction()

# _sushi_sycl_link_device_code(<target> <options>)
#   Links <target> with the options of a device link. A static or object library hands them to what
#   links it, except to a library that takes the device object of each module instead.
function(_sushi_sycl_link_device_code target options)
    if("${options}" STREQUAL "")
        return()
    endif()
    get_target_property(type ${target} TYPE)
    if(type STREQUAL "STATIC_LIBRARY" OR type STREQUAL "OBJECT_LIBRARY")
        set(takes_objects "$<BOOL:$<TARGET_PROPERTY:SUSHI_SYCL_TAKES_DEVICE_OBJECTS>>")
        target_link_options(${target} INTERFACE "$<$<NOT:${takes_objects}>:${options}>")
    else()
        target_link_options(${target} PRIVATE "${options}")
    endif()
endfunction()

# sushi_sycl_link_device_objects(<library> MODULE <module> [DEVICE_SOURCES <source>...])
#   Links the device code of the static library <module> once, on its own, into one host object, and
#   gives <library>, the shared library that holds <module>, that object. <library> then links for
#   the host alone, so a change to one module links the device code of that module and no other.
#   DEVICE_SOURCES names the device units of <module> as sushi_sycl_target() was given them; without
#   it every unit of <module> is one. A kernel calls no device function of another module, since
#   each module's device code is complete on its own.
#
#   A target that links the archive of <module> itself still links its device code with its own.
#   On a toolchain that cannot link a module alone, <library> links as sushi_sycl_target() has it
#   with DEVICE_LINK, which is nothing where the objects are finished.
function(sushi_sycl_link_device_objects library)
    cmake_parse_arguments(ARG "" "MODULE" "DEVICE_SOURCES" ${ARGN})
    if(ARG_UNPARSED_ARGUMENTS OR NOT ARG_MODULE)
        message(FATAL_ERROR
            "sushi_sycl_link_device_objects(${library}): MODULE <module> is required and "
            "'${ARG_UNPARSED_ARGUMENTS}' is not an argument.")
    endif()
    foreach(target IN ITEMS ${library} ${ARG_MODULE})
        if(NOT TARGET ${target})
            message(FATAL_ERROR
                "sushi_sycl_link_device_objects(${library}): no target ${target} exists.")
        endif()
    endforeach()
    get_target_property(type ${ARG_MODULE} TYPE)
    if(NOT type STREQUAL "STATIC_LIBRARY")
        message(FATAL_ERROR
            "sushi_sycl_link_device_objects(${library}): ${ARG_MODULE} is ${type}; a module with a "
            "device object is a STATIC library.")
    endif()

    sushi_sycl_require_toolchain()
    sushi_sycl_toolchain_links_modules(links_modules)
    get_target_property(takes_objects ${library} SUSHI_SYCL_TAKES_DEVICE_OBJECTS)
    if(NOT takes_objects)
        if(links_modules)
            sushi_sycl_target(${library} HOST_HEADERS)
        else()
            sushi_sycl_target(${library} DEVICE_LINK)
        endif()
        set_target_properties(${library} PROPERTIES SUSHI_SYCL_TAKES_DEVICE_OBJECTS ON)
    endif()
    if(links_modules)
        _sushi_sycl_device_unit_objects(${ARG_MODULE} units "${ARG_DEVICE_SOURCES}")
        sushi_sycl_toolchain_link_module(${library} ${ARG_MODULE} "${units}")
    endif()
endfunction()

# _sushi_sycl_device_unit_objects(<module> <out> <device sources>)
#   Sets <out> to the expression that lists the objects of <module>'s units named in the list
#   <device sources>, or of all its units when the list is empty.
function(_sushi_sycl_device_unit_objects module out device_sources)
    set(objects "$<TARGET_OBJECTS:${module}>")
    if(device_sources)
        set(names "")
        foreach(source IN LISTS device_sources)
            get_filename_component(name "${source}" NAME)
            string(REGEX REPLACE "([][+.*()^$?|\\])" "\\\\\\1" name "${name}")
            list(APPEND names "${name}")
        endforeach()
        list(JOIN names "|" pattern)
        set(objects "$<FILTER:${objects},INCLUDE,/(${pattern})\\.(o|obj)$>")
    endif()
    set(${out} "${objects}" PARENT_SCOPE)
endfunction()
