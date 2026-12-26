# Dpcpp.cmake
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# What the two toolchains with DPC++'s driver share, intel/llvm's clang++ and Intel oneAPI: the
# options of a device unit and of a device link, the spelling of the devices, and the libraries of
# the SYCL runtime.

# The most device-code jobs one SYCL link runs at once and what each needs, so that the concurrent
# links of a build do not spill to the page file on a 16 GB machine.
set_property(GLOBAL PROPERTY SUSHI_DPCPP_MAX_LINK_JOBS 4)
set_property(GLOBAL PROPERTY SUSHI_DPCPP_MEMORY_PER_LINK_JOB_MB 2048)
set_property(GLOBAL PROPERTY SUSHI_DPCPP_MEMORY_RESERVE_MB 1536)

# _sushi_dpcpp_prepare_project()
#   Keeps the linker from listing the files it read. On Linux it lists objects the driver unpacked
#   for the one link and deleted, so every build would link every program again.
macro(_sushi_dpcpp_prepare_project)
    set(CMAKE_LINK_DEPENDS_USE_LINKER FALSE)
endmacro()

# _sushi_dpcpp_link_jobs(<out>)
#   Sets <out> to the device-code jobs one SYCL link runs at once: SUSHI_SYCL_DEVICE_LINK_JOBS when
#   set, else what half the logical cores and the memory above the reserve allow, up to the most.
function(_sushi_dpcpp_link_jobs out)
    if(SUSHI_SYCL_DEVICE_LINK_JOBS)
        set(${out} ${SUSHI_SYCL_DEVICE_LINK_JOBS} PARENT_SCOPE)
        return()
    endif()
    get_property(most GLOBAL PROPERTY SUSHI_DPCPP_MAX_LINK_JOBS)
    get_property(memory_per_job GLOBAL PROPERTY SUSHI_DPCPP_MEMORY_PER_LINK_JOB_MB)
    get_property(reserve GLOBAL PROPERTY SUSHI_DPCPP_MEMORY_RESERVE_MB)
    cmake_host_system_information(RESULT memory QUERY TOTAL_PHYSICAL_MEMORY)
    cmake_host_system_information(RESULT cores QUERY NUMBER_OF_LOGICAL_CORES)
    math(EXPR jobs "(${memory} - ${reserve}) / ${memory_per_job}")
    math(EXPR core_jobs "${cores} / 2")
    foreach(bound IN ITEMS ${core_jobs} ${most})
        if(bound LESS jobs)
            set(jobs ${bound})
        endif()
    endforeach()
    if(jobs LESS 1)
        set(jobs 1)
    endif()
    set(${out} ${jobs} PARENT_SCOPE)
endfunction()

# _sushi_dpcpp_devices(<out_compile> <out_link>)
#   Sets the two to the options that name the devices: those of SUSHI_SYCL_TARGETS, or the options
#   of the interface target the packages published theirs on.
function(_sushi_dpcpp_devices out_compile out_link)
    set(compile "")
    set(link "")
    get_property(published GLOBAL PROPERTY SUSHI_SYCL_DEVICES_OF)
    if(SUSHI_SYCL_TARGETS)
        _sushi_dpcpp_spell_devices(targets ${SUSHI_SYCL_TARGETS})
        list(JOIN targets "," target_list)
        set(compile "-fsycl-targets=${target_list}")
        set(link "${compile}")
    elseif(TARGET "${published}")
        _sushi_sycl_interface_options(${published} compile link)
    else()
        _sushi_dpcpp_report_no_devices()
    endif()
    set(${out_compile} "${compile}" PARENT_SCOPE)
    set(${out_link} "${link}" PARENT_SCOPE)
endfunction()

# _sushi_dpcpp_report_no_devices()
#   Says once that kernels are compiled for SPIR-V alone, since a GPU a package was built for is
#   missing from a program without a word otherwise.
function(_sushi_dpcpp_report_no_devices)
    get_property(reported GLOBAL PROPERTY SUSHI_DPCPP_REPORTED_NO_DEVICES)
    if(NOT reported)
        message(STATUS "SYCL devices: spir64, compiled at run time. No package this build found "
                       "states others, and SUSHI_SYCL_TARGETS names none.")
        set_property(GLOBAL PROPERTY SUSHI_DPCPP_REPORTED_NO_DEVICES TRUE)
    endif()
endfunction()

# _sushi_dpcpp_options(<out_compile> <out_link>)
#   Sets the two to -fsycl, the devices, -O3 device optimisation in every build type,
#   SUSHI_SYCL_DEVICE_FLAGS, and for the link SUSHI_SYCL_DEVICE_LINK_FLAGS and the job bound.
function(_sushi_dpcpp_options out_compile out_link)
    _sushi_dpcpp_devices(device_compile device_link)
    set(compile -fsycl ${device_compile} "SHELL:-Xarch_device -O3" ${SUSHI_SYCL_DEVICE_FLAGS})
    set(link -fsycl ${device_link} -O3 ${SUSHI_SYCL_DEVICE_FLAGS} ${SUSHI_SYCL_DEVICE_LINK_FLAGS})
    _sushi_dpcpp_link_jobs(jobs)
    if(jobs GREATER 1)
        list(APPEND link "-fsycl-max-parallel-link-jobs=${jobs}")
    endif()
    # On Windows, AMD offload rejects -fuse-ld=lld-link; -fuse-ld=lld serves both host and device.
    # AMD's device libraries hold a 4-byte wchar_t, and the device code of Windows a 2-byte one.
    if(WIN32 AND "${device_compile}" MATCHES "amdgcn|amd_gpu_")
        set(wide_char "SHELL:-Xsycl-target-frontend=amdgcn-amd-amdhsa -fno-short-wchar")
        list(APPEND compile "${wide_char}")
        list(APPEND link "${wide_char}" "-fuse-ld=lld")
    endif()
    set(${out_compile} "${compile}" PARENT_SCOPE)
    set(${out_link} "${link}" PARENT_SCOPE)
endfunction()

# _sushi_dpcpp_spell_devices(<out> <device>...)
#   Sets <out> to the devices as -fsycl-targets takes them. The CPU is an OpenCL device there, which
#   takes SPIR-V as an Intel GPU does.
function(_sushi_dpcpp_spell_devices out)
    set(devices ${ARGN})
    list(TRANSFORM devices REPLACE "^(cpu|host)$" "spir64")
    set(nvidia ${devices})
    list(FILTER nvidia INCLUDE REGEX "^nvidia_gpu_sm_[0-9]+$")
    if(nvidia)
        _sushi_dpcpp_nvidia_device(one ${nvidia})
        list(TRANSFORM devices REPLACE "^nvidia_gpu_sm_[0-9]+$" "${one}")
    endif()
    list(REMOVE_DUPLICATES devices)
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

# The compute capabilities NVIDIA has published, oldest first.
set_property(GLOBAL PROPERTY SUSHI_NVIDIA_CAPABILITIES
    50 52 53 60 61 62 70 72 75 80 86 87 88 89 90 100 101 103 110 120 121)

# _sushi_dpcpp_nvidia_device(<out> <device>...)
#   Sets <out> to the one device a program is compiled for when it has to run on every NVIDIA card
#   named: the oldest, or the last one before it the compiler has a name for. The runtime hands a
#   card the first NVIDIA image it holds, whatever its architecture, so a second image is never
#   safe. The driver compiles the PTX of an older architecture for a newer card.
function(_sushi_dpcpp_nvidia_device out)
    set(devices ${ARGN})
    list(REMOVE_DUPLICATES devices)
    list(SORT devices COMPARE NATURAL)
    list(GET devices 0 oldest)
    set(chosen "${oldest}")
    _sushi_dpcpp_names_device(named "${oldest}")
    if(NOT named)
        string(REGEX REPLACE "^nvidia_gpu_sm_" "" capability "${oldest}")
        get_property(older GLOBAL PROPERTY SUSHI_NVIDIA_CAPABILITIES)
        list(REVERSE older)
        foreach(candidate IN LISTS older)
            if(candidate LESS capability)
                _sushi_dpcpp_names_device(named "nvidia_gpu_sm_${candidate}")
                if(named)
                    set(chosen "nvidia_gpu_sm_${candidate}")
                    break()
                endif()
            endif()
        endforeach()
    endif()
    if(NOT devices STREQUAL chosen)
        string(REPLACE ";" ", " named_devices "${devices}")
        set(line "SYCL devices: one image for ${chosen} serves ${named_devices}")
        get_property(said GLOBAL PROPERTY SUSHI_DPCPP_SAID)
        if(NOT line IN_LIST said)
            set_property(GLOBAL APPEND PROPERTY SUSHI_DPCPP_SAID "${line}")
            message(STATUS "${line}")
        endif()
    endif()
    set(${out} "${chosen}" PARENT_SCOPE)
endfunction()

# _sushi_dpcpp_names_device(<out> <device>)
#   Sets <out> to FALSE when the driver refuses the name of <device>. It compiles nothing for the
#   answer, and a compiler that cannot be asked is taken to know the device.
function(_sushi_dpcpp_names_device out device)
    string(MD5 key "${CMAKE_CXX_COMPILER};${CMAKE_CXX_COMPILER_VERSION};${device}")
    if(NOT DEFINED CACHE{SUSHI_SYCL_NAMES_${key}})
        execute_process(
            COMMAND "${CMAKE_CXX_COMPILER}" -fsycl "-fsycl-targets=${device}" "-###"
                -x c++ -c "${CMAKE_CURRENT_FUNCTION_LIST_FILE}"
            RESULT_VARIABLE status OUTPUT_VARIABLE output ERROR_VARIABLE output)
        set(answer TRUE)
        if(output MATCHES "SYCL target is invalid")
            set(answer FALSE)
        endif()
        set(SUSHI_SYCL_NAMES_${key} ${answer} CACHE INTERNAL "Does the compiler know ${device}")
    endif()
    set(${out} "$CACHE{SUSHI_SYCL_NAMES_${key}}" PARENT_SCOPE)
endfunction()

# _sushi_dpcpp_takes_device(<out> <device>)
#   See sushi_sycl_takes_device(). An NVIDIA card is served by the image of an older one.
function(_sushi_dpcpp_takes_device out device)
    set(answer TRUE)
    if(NOT device MATCHES "^(cpu|host|nvidia_gpu_sm_[0-9]+)$")
        _sushi_dpcpp_names_device(answer "${device}")
    endif()
    set(${out} "${answer}" PARENT_SCOPE)
endfunction()

# The devices that reach every GPU: SPIR-V, the oldest NVIDIA architecture whose PTX the kernels of
# the stack need, which every newer card runs, and each Radeon, whose code runs on its own card alone.
set_property(GLOBAL PROPERTY SUSHI_DPCPP_PORTABLE_DEVICES
    spir64 nvidia_gpu_sm_75
    amd_gpu_gfx1010 amd_gpu_gfx1011 amd_gpu_gfx1012 amd_gpu_gfx1013
    amd_gpu_gfx1030 amd_gpu_gfx1031 amd_gpu_gfx1032 amd_gpu_gfx1033 amd_gpu_gfx1034 amd_gpu_gfx1035
    amd_gpu_gfx1036
    amd_gpu_gfx1100 amd_gpu_gfx1101 amd_gpu_gfx1102 amd_gpu_gfx1103
    amd_gpu_gfx1150 amd_gpu_gfx1151 amd_gpu_gfx1152 amd_gpu_gfx1153
    amd_gpu_gfx1200 amd_gpu_gfx1201)

# _sushi_dpcpp_portable_devices(<out>)
#   See sushi_sycl_portable_devices(). A card the compiler has no name for is left out with one line.
#   An NVIDIA card among the tuned ones needs no regard here: _sushi_dpcpp_spell_devices() makes one
#   image, for the oldest.
function(_sushi_dpcpp_portable_devices out)
    get_property(portable GLOBAL PROPERTY SUSHI_DPCPP_PORTABLE_DEVICES)
    set(devices "")
    set(unknown "")
    foreach(device IN LISTS portable)
        _sushi_dpcpp_takes_device(taken "${device}")
        if(taken)
            list(APPEND devices "${device}")
        else()
            list(APPEND unknown "${device}")
        endif()
    endforeach()
    if(unknown)
        list(JOIN unknown ", " names)
        message(STATUS "SYCL devices: this compiler has no name for ${names}")
    endif()
    set(${out} "${devices}" PARENT_SCOPE)
endfunction()

# _sushi_dpcpp_publish_devices(<out> <target> <devices> <options> <build options> <precise>)
#   Puts the devices and their options on the interface of <target>. SPIR-V alone is the driver's
#   own default, so no option states it.
function(_sushi_dpcpp_publish_devices out target devices options build_options precise)
    _sushi_dpcpp_spell_devices(devices ${devices})
    set(${out} "${devices}" PARENT_SCOPE)
    if(devices STREQUAL "spir64")
        message(STATUS "SYCL devices: spir64, compiled at run time")
        return()
    endif()
    list(JOIN devices "," target_list)
    set(published "-fsycl-targets=${target_list}" ${options})
    # An ahead-of-time device lowers fp32 division and sqrt to approximations unless told otherwise.
    if(precise)
        list(APPEND published -foffload-fp32-prec-div -foffload-fp32-prec-sqrt)
    endif()
    foreach(option IN LISTS build_options)
        list(APPEND published "$<BUILD_INTERFACE:${option}>")
    endforeach()
    # The device code is generated at link, so the link carries the options too.
    target_compile_options(${target} INTERFACE ${published})
    target_link_options(${target} INTERFACE ${published})
    message(STATUS "SYCL devices: ${target_list}")
endfunction()

# _sushi_dpcpp_runtime(<out_patterns> <out_optional> <out_folder>)
#   Sets the three to the libraries beside the compiler. The runtime's major version is part of its
#   file name (sycl8.dll, sycl9.dll), and the patterns leave out the debug variants (sycl9d.dll).
#   The SYCL runtime opens the Unified Runtime adapters by name; a bundle ships those of the
#   backends it supports.
function(_sushi_dpcpp_runtime out_patterns out_optional out_folder)
    get_filename_component(folder "${CMAKE_CXX_COMPILER}" DIRECTORY)
    set(${out_patterns} "sycl.dll" "sycl[0-9].dll" "sycl[0-9][0-9].dll" PARENT_SCOPE)
    set(${out_optional}
        ur_loader
        ur_adapter_opencl
        ur_adapter_cuda
        ur_adapter_hip
        ur_adapter_level_zero
        ur_adapter_level_zero_v2
        ur_win_proxy_loader
        umf
        PARENT_SCOPE)
    set(${out_folder} "${folder}" PARENT_SCOPE)
endfunction()
