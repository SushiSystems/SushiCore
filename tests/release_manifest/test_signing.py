# test_signing.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests that a plain class satisfies the signer and verifier interfaces."""

import pytest

from sushicore.release_manifest.signing import ReleaseSigner, ReleaseVerifier

pytestmark = pytest.mark.small


class _Reversing:
    """Signs by reversing the payload, and accepts exactly that signature."""

    def sign(self, payload: bytes) -> bytes:
        return payload[::-1]

    def is_signed_by_publisher(self, payload: bytes, signature: bytes) -> bool:
        return signature == payload[::-1]


def test_a_class_with_the_two_methods_serves_as_signer_and_verifier():
    signer: ReleaseSigner = _Reversing()
    verifier: ReleaseVerifier = _Reversing()

    assert verifier.is_signed_by_publisher(b"abc", signer.sign(b"abc"))
    assert not verifier.is_signed_by_publisher(b"abd", signer.sign(b"abc"))
