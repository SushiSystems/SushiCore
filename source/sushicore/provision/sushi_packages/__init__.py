# __init__.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Sushi libraries consumed as built packages: key, store, builder and resolver.

See `the prebuilt sushi packages spec in the version history`.
"""

from .consumer_build import RunDirs, configure_arguments, search_path_variable
from .consumer_tree import IConsumerTree
from .default_resolver import default_resolver, effective_keep
from .package_error import PackageConflictError, PackageError
from .package_request import PackageRequest
from .package_resolver import PackageResolver
from .package_rules import PackageRules
from .package_set import PackageSet, ResolvedPackage
from .toolchain_choice import ToolchainChoice

__all__ = [
    "IConsumerTree",
    "RunDirs",
    "PackageConflictError",
    "PackageError",
    "PackageRequest",
    "PackageResolver",
    "PackageRules",
    "PackageSet",
    "ResolvedPackage",
    "ToolchainChoice",
    "configure_arguments",
    "default_resolver",
    "effective_keep",
    "search_path_variable",
]
