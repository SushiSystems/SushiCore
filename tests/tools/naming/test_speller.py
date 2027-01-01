# test_speller.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the judgement of one name."""

from __future__ import annotations

import unittest

import pytest

from sushicore.tools.naming.acronym_table import spellings
from sushicore.tools.naming.speller import Speller

K_SPELLER = Speller(spellings())


pytestmark = pytest.mark.small


class SpellerTest(unittest.TestCase):
    def test_wrong_spellings_are_found(self) -> None:
        cases = {
            "BodyId": "ID", "TaskIds": "IDs", "HttpServer": "HTTP", "SyclQueue": "SYCL",
            "getApiKey": "API", "Utf8Reader": "UTF8", "Sha256": "SHA256", "Ipv4Address": "IPv4",
            "Vec3Soa": "SoA", "ImguiLayer": "ImGui",
        }
        for name, right in cases.items():
            with self.subTest(name):
                self.assertEqual([right], [found for _, found in K_SPELLER.wrong_words(name)])

    def test_right_spellings_pass(self) -> None:
        for name in ("BodyID", "TaskIDs", "HTTPAPIClient", "body_id", "httpClient", "bodyID", "IoTDevice",
                     "IPv4Address", "GPUs", "K_API_URL", "SimWorld", "CenterOfMass", "Identity", "Uint8",
                     "ImGuiContext", "CompleteIoU", "CfgCase"):
            with self.subTest(name):
                self.assertEqual([], K_SPELLER.wrong_words(name))
