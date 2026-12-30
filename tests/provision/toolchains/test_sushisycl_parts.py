# test_sushisycl_parts.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Every part of an installation of SushiSYCL answers its contract."""

from __future__ import annotations

import pytest

from sushicore.provision.toolchains.front_end_bundle import FrontEndBundle
from sushicore.provision.toolchains.sushisycl_package import SushiSyclPackage
from sushicore.provision.toolchains.sushisycl_parts import FrontEndProvider, PackageProvider

pytestmark = pytest.mark.small


@pytest.mark.parametrize(("part", "contract"), [
    (SushiSyclPackage(), PackageProvider), (FrontEndBundle(), FrontEndProvider),
], ids=["package", "front end"])
def test_a_part_answers_the_contract_the_installer_asks(part, contract):
    """Check that the installer can take each part without knowing its class."""
    assert isinstance(part, contract)
