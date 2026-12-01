# test_ed25519.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the Ed25519 signer and verifier of a release manifest."""

import sys

import pytest

from sushicore.release_manifest.ed25519 import Ed25519Signer, Ed25519Verifier, generate_key_pair
from sushicore.release_manifest.errors import ReleaseManifestError

pytestmark = pytest.mark.small

# RFC 8032, section 7.1, test 2: a one-byte message.
K_PRIVATE = bytes.fromhex("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb")
K_PUBLIC = bytes.fromhex("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c")
K_MESSAGE = bytes.fromhex("72")
K_SIGNATURE = bytes.fromhex(
    "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
    "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")


def test_the_signature_of_the_rfc_8032_vector_is_the_one_the_rfc_gives():
    assert Ed25519Signer(K_PRIVATE).sign(K_MESSAGE) == K_SIGNATURE


def test_the_verifier_accepts_the_rfc_signature_and_refuses_another_message():
    verifier = Ed25519Verifier(K_PUBLIC)

    assert verifier.is_signed_by_publisher(K_MESSAGE, K_SIGNATURE)
    assert not verifier.is_signed_by_publisher(b"other", K_SIGNATURE)


def test_a_signature_of_another_key_is_refused():
    other_private, _ = generate_key_pair()

    assert not Ed25519Verifier(K_PUBLIC).is_signed_by_publisher(
        K_MESSAGE, Ed25519Signer(other_private).sign(K_MESSAGE))


def test_a_generated_pair_signs_and_verifies():
    private, public = generate_key_pair()

    assert (len(private), len(public)) == (32, 32)
    assert Ed25519Verifier(public).is_signed_by_publisher(b"m", Ed25519Signer(private).sign(b"m"))


@pytest.mark.parametrize("build", [Ed25519Signer, Ed25519Verifier])
def test_a_key_that_is_not_32_bytes_is_refused(build):
    with pytest.raises(ReleaseManifestError, match="is 32 bytes; this one is 3"):
        build(b"abc")


@pytest.fixture
def without_cryptography(monkeypatch):
    """Makes every import of the `cryptography` package fail, as without the `release` extra."""
    loaded = [name for name in sys.modules if name.startswith("cryptography.")]
    for name in ["cryptography", *loaded]:
        monkeypatch.setitem(sys.modules, name, None)


@pytest.mark.parametrize("call", [
    generate_key_pair,
    lambda: Ed25519Signer(K_PRIVATE),
    lambda: Ed25519Verifier(K_PUBLIC),
], ids=["generate_key_pair", "Ed25519Signer", "Ed25519Verifier"])
def test_an_entry_without_cryptography_names_the_release_extra(without_cryptography, call):
    with pytest.raises(ReleaseManifestError, match=r"pip install sushicore\[release\]"):
        call()
