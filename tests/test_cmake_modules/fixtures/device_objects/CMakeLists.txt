# CMakeLists.txt
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.

# One shared library of two static modules, each with a device unit, and a program that links one
# module's archive. The tree is configured and never built, so no SYCL compiler is needed.

cmake_minimum_required(VERSION 3.29)
include(SushiBuild)
project(device_objects LANGUAGES CXX)

# The folder that sushi_sycl_target() would find beside a SYCL compiler.
function(sushi_sycl_include_dir out)
    set(${out} "${CMAKE_CURRENT_SOURCE_DIR}" PARENT_SCOPE)
endfunction()
set(SushiRuntime_SYCL_TOOLCHAIN intel-llvm)
set(SUSHI_SYCL_TARGETS spir64)
set(SUSHI_SYCL_DEVICE_LINK_FLAGS "SHELL:-mllvm -demo-link-flag")

add_library(whole SHARED host.cpp)
foreach(module IN ITEMS first second)
    add_library(${module} STATIC ${module}_kernel.cpp host.cpp)
    sushi_sycl_target(${module} DEVICE_SOURCES ${module}_kernel.cpp)
    target_link_libraries(whole PRIVATE ${module})
    sushi_sycl_link_device_objects(whole MODULE ${module} DEVICE_SOURCES ${module}_kernel.cpp)
endforeach()

add_executable(archive_user host.cpp)
target_link_libraries(archive_user PRIVATE first)
if(DEVICE_OBJECT_OF_A_SHARED_MODULE)
    add_library(shared_module SHARED host.cpp)
    sushi_sycl_link_device_objects(whole MODULE shared_module)
endif()
