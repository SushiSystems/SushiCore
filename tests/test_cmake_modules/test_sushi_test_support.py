# test_sushi_test_support.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""What sushi_test_support() gives a test program in a real tree."""

import pytest

from sushicore.cmake_modules import K_CMAKE_MODULES

#: The folder of the test support headers in the package.
K_SUPPORT = (K_CMAKE_MODULES.parent / "tools" / "testing" / "support").resolve()


@pytest.mark.medium
def test_test_support_puts_the_package_folder_of_tolerance_hpp_on_the_include_path(basic_tree):
    command = basic_tree.compile_command("probe.cpp").replace("\\", "/")
    assert (K_SUPPORT / "tolerance.hpp").is_file()
    assert K_SUPPORT.as_posix() in command
