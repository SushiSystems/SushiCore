# nested_build.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Names the variables a build hands the CLI of a library it builds, and reads them back.

The reasoning is in docs/design/SYCL_TOOLCHAINS/README.md, "How the choice travels".
"""

from __future__ import annotations

from dataclasses import fields
from typing import Any, Mapping, TypeVar

from .environment import Environment, ProcessEnvironment

_C = TypeVar("_C")

#: Set in every nested build, so a library's CLI knows its ``<NAME>_PACKAGE`` came from a build.
K_MARKER = "SUSHISTACK_PACKAGE_NESTED"

#: Carries the consumer's compiler, which outranks the one the library's settings name.
K_COMPILER = "SUSHISTACK_CXX"

#: The field :data:`K_COMPILER` is read into.
K_COMPILER_FIELD = "stack_cxx"

#: Starts the variable of each setting of the consumer's toolchain, the setting's name after it.
K_TOOLCHAIN_PREFIX = "SUSHISTACK_SYCL_"

#: The setting that names the toolchain, read from ``SUSHISTACK_SYCL_TOOLCHAIN``.
K_TOOLCHAIN_FIELD = "toolchain"


def toolchain_variable(field: str) -> str:
    """Return the variable that hands down the toolchain setting *field*."""
    return f"{K_TOOLCHAIN_PREFIX}{field.upper()}"


def handed_down(names: Mapping[str, str]) -> dict[str, str]:
    """Return the variables of the toolchain settings *names*, by variable."""
    return {toolchain_variable(field): value for field, value in names.items()}


def choice_variable(field: str) -> str:
    """Return the variable :func:`take_choices` reads the setting *field* from."""
    return K_COMPILER if field == K_COMPILER_FIELD else toolchain_variable(field)


def is_handed_down(variable: str) -> bool:
    """Tell whether *variable* carries a choice of the build above."""
    return variable.upper().startswith(K_TOOLCHAIN_PREFIX) or variable.upper() == K_COMPILER


def take_choices(settings: _C, environment: Environment | None = None) -> _C:
    """Write the choices of the build above into the fields *settings* declares, and return it.

    Args:
        settings: A dataclass instance.
        environment: The variables read; the process environment when None.
    """
    env: Any = ProcessEnvironment() if environment is None else environment
    for item in fields(settings):  # type: ignore[arg-type]
        value = env.get(choice_variable(item.name))
        if value:
            setattr(settings, item.name, value)
    return settings
