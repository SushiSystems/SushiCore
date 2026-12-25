# test_c_abi.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests for `[module].abi` and `[module].own_toolchain` parsing in deps_fragment."""

from __future__ import annotations

import pytest

from sushicore import deps_fragment
from sushicore.errors import ConfigError

pytestmark = pytest.mark.medium


def test_fragment_parses_c_abi_and_own_toolchain(tmp_path):
    """abi = 'c' and own_toolchain = true parse onto Fragment."""
    path = tmp_path / "sushistack.deps.toml"
    path.write_text('[module]\nabi = "c"\nown_toolchain = true\ndepends_on = []\n',
                    encoding="utf-8")
    frag = deps_fragment.read(path)
    assert frag is not None
    assert frag.abi == "c"
    assert frag.own_toolchain is True


def test_fragment_rejects_own_toolchain_without_c_abi(tmp_path):
    """own_toolchain = true is rejected unless abi = 'c'."""
    path = tmp_path / "sushistack.deps.toml"
    path.write_text('[module]\nabi = "cpp"\nown_toolchain = true\ndepends_on = []\n',
                    encoding="utf-8")
    with pytest.raises(ConfigError):
        deps_fragment.read(path)
