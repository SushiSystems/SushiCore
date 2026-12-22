# test_sushi_sycl_target.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""How the SYCL target module shapes device options, read from a CMake script run."""

import pytest


@pytest.mark.medium
def test_source_options_split_a_shell_group_into_its_words(run_script):
    done = run_script(
        'include("${SUSHI_MODULES}/SushiSyclTarget.cmake")\n'
        'sushi_sycl_source_options(options -fsycl "SHELL:-Xarch_device -O3")\n'
        'message(STATUS "options=[${options}]")\n')
    assert done.code == 0, done.output
    assert done.says("options=[-fsycl;-Xarch_device;-O3]"), done.output


@pytest.mark.medium
def test_source_options_keep_a_plain_option_with_a_space_whole(run_script):
    done = run_script(
        'include("${SUSHI_MODULES}/SushiSyclTarget.cmake")\n'
        'sushi_sycl_source_options(options "--cuda-path=C:/Program Files/CUDA")\n'
        'message(STATUS "options=[${options}]")\n')
    assert done.code == 0, done.output
    assert done.says("options=[--cuda-path=C:/Program Files/CUDA]"), done.output


@pytest.fixture(scope="module")
def device_objects_tree(configure):
    """Return the device object fixture configured once."""
    done = configure("device_objects")
    assert done.code == 0, done.output
    return done


def _device_object_command(tree, module: str) -> str:
    """Return the build.ninja command that links the device object of *module*."""
    lines = (tree.tree / "build.ninja").read_text(encoding="utf-8").splitlines()
    commands = [line for line in lines if "COMMAND = " in line and f"{module}_device.rsp" in line]
    assert len(commands) == 1, f"build.ninja holds {len(commands)} device links of {module}"
    return commands[0]


@pytest.mark.medium
@pytest.mark.parametrize("module", ["first", "second"])
def test_device_object_links_its_modules_device_units_alone(device_objects_tree, module):
    units = (device_objects_tree.tree / f"{module}_device.rsp").read_text(encoding="utf-8").split()
    assert len(units) == 1 and f"{module}_kernel.cpp" in units[0], units


@pytest.mark.medium
def test_device_object_command_takes_the_link_only_flags_as_words(device_objects_tree):
    command = _device_object_command(device_objects_tree, "first")
    assert "-fsycl-link" in command and "-mllvm -demo-link-flag" in command, command


@pytest.mark.medium
@pytest.mark.parametrize("module", ["first", "second"])
def test_library_of_device_objects_links_each_object(device_objects_tree, module):
    assert f"{module}_device.o" in device_objects_tree.link_block("whole")


@pytest.mark.medium
def test_library_of_device_objects_links_for_the_host_alone(device_objects_tree):
    assert "-fsycl" not in device_objects_tree.link_block("whole")


@pytest.mark.medium
def test_program_of_a_module_archive_links_its_device_code(device_objects_tree):
    assert "-fsycl-targets=spir64" in device_objects_tree.link_block("archive_user")


@pytest.mark.medium
def test_device_object_of_a_shared_module_stops_the_configure(configure):
    done = configure("device_objects", "-DDEVICE_OBJECT_OF_A_SHARED_MODULE=ON")
    assert done.code != 0
    assert done.says("a module with a device object is a STATIC library"), done.output
