# test_errors.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Tests the error a release manifest reports."""

import pytest

from sushicore.errors import SushiCoreError
from sushicore.release_manifest.errors import (
    FileDifference,
    FileProblem,
    ReleaseManifestError,
    ReleaseRefusal,
)

pytestmark = pytest.mark.small


def test_a_release_manifest_error_is_a_sushicore_error():
    assert issubclass(ReleaseManifestError, SushiCoreError)


def test_an_error_built_from_a_message_alone_carries_no_reason_and_no_problem():
    error = ReleaseManifestError("text")

    assert (str(error), error.reason, error.problems) == ("text", None, ())


def test_an_error_keeps_the_reason_and_the_problems_it_was_given():
    problem = FileProblem("bin/a.dll", FileDifference.CHANGED)

    error = ReleaseManifestError("text", reason=ReleaseRefusal.FILES_DIFFER, problems=[problem])

    assert (error.reason, error.problems) == (ReleaseRefusal.FILES_DIFFER, (problem,))


def test_a_file_problem_describes_itself_as_its_path_and_its_difference():
    problem = FileProblem("a.txt", FileDifference.UNNAMED)

    assert problem.describe() == "a.txt: not named by the manifest"
