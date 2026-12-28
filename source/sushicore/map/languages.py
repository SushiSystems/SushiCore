# languages.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Lists the languages the map reads."""

from __future__ import annotations

from .c_language import CLanguage
from .python_language import PythonLanguage
from .source_language import LanguageMaker


#: Every language, each with other files than the ones before it.
K_LANGUAGES: tuple[LanguageMaker, ...] = (CLanguage, PythonLanguage)
