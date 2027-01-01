# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""The documentation bundle: what a repository publishes to docs.sushisystems.io."""

from __future__ import annotations

from ..deprecated_name import warn_deprecated
from .api_reference import APISource
from .bundle_manifest import K_SCHEMA_VERSION
from .commands import register_docs_commands
from .errors import (
    APIReferenceError,
    DocsBundleError,
    PageError,
    PublishListError,
    ReleaseError,
)
from .producer import K_DEFAULT_OUTPUT, BundleProducer, BundleRequest, BundleResult

__all__ = [
    "APIReferenceError",
    "APISource",
    "BundleProducer",
    "BundleRequest",
    "BundleResult",
    "DocsBundleError",
    "K_DEFAULT_OUTPUT",
    "K_SCHEMA_VERSION",
    "PageError",
    "PublishListError",
    "ReleaseError",
    "register_docs_commands",
]

#: Names kept for one release beside the spelling that replaced them.
K_OLD_NAMES = {"ApiReferenceError": "APIReferenceError", "ApiSource": "APISource"}


def __getattr__(name: str) -> object:
    """Returns the object an old name stood for and warns that the name is deprecated."""
    if name not in K_OLD_NAMES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    warn_deprecated(name, K_OLD_NAMES[name])
    return globals()[K_OLD_NAMES[name]]
