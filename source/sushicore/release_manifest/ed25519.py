# ed25519.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Signs and checks a release manifest with an Ed25519 key pair."""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import final

from .errors import ReleaseManifestError

K_KEY_BYTES = 32
K_MISSING_LIBRARY = ("Ed25519 signing and checking need the `cryptography` package; install it "
                     "with `pip install sushicore[release]`")


def _cryptography(name: str) -> ModuleType:
    """Returns the module `cryptography.<name>`, imported at first use.

    Raises:
        ReleaseManifestError: The `cryptography` package is not installed.
    """
    try:
        return importlib.import_module(f"cryptography.{name}")
    except ImportError as error:
        raise ReleaseManifestError(K_MISSING_LIBRARY) from error


def _keys() -> ModuleType:
    """Returns the Ed25519 module of `cryptography`."""
    return _cryptography("hazmat.primitives.asymmetric.ed25519")


def generate_key_pair() -> tuple[bytes, bytes]:
    """Returns a new private key and its public key, 32 raw bytes each."""
    private = _keys().Ed25519PrivateKey.generate()
    serialization = _cryptography("hazmat.primitives.serialization")
    return (
        private.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                              serialization.NoEncryption()),
        private.public_key().public_bytes(serialization.Encoding.Raw,
                                          serialization.PublicFormat.Raw))


def _checked(key: bytes, kind: str) -> bytes:
    """Returns *key* when it is 32 bytes long."""
    if len(key) != K_KEY_BYTES:
        raise ReleaseManifestError(f"an Ed25519 {kind} key is {K_KEY_BYTES} bytes; this one is "
                                   f"{len(key)}")
    return key


@final
class Ed25519Signer:
    """Signs with one Ed25519 private key."""

    def __init__(self, private_key: bytes) -> None:
        """Takes the 32 raw bytes of the private key."""
        self._key = _keys().Ed25519PrivateKey.from_private_bytes(_checked(private_key, "private"))

    def sign(self, payload: bytes) -> bytes:
        """Returns the 64-byte signature of *payload*."""
        return self._key.sign(payload)


@final
class Ed25519Verifier:
    """Checks signatures against one Ed25519 public key."""

    def __init__(self, public_key: bytes) -> None:
        """Takes the 32 raw bytes of the publisher's public key."""
        self._key = _keys().Ed25519PublicKey.from_public_bytes(_checked(public_key, "public"))

    def is_signed_by_publisher(self, payload: bytes, signature: bytes) -> bool:
        """Reports whether *signature* is this key's signature of *payload*."""
        invalid_signature = _cryptography("exceptions").InvalidSignature
        try:
            self._key.verify(signature, payload)
        except invalid_signature:
            return False
        return True
