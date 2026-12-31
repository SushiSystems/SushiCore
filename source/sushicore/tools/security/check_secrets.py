# check_secrets.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Checks that no file holds a private key or a token with its issuer's own prefix.

Usage: python -m sushicore.tools.security.check_secrets [repository root] [--report] [--rule NAME]

Only shapes an issuer fixes are read, so a finding is a secret or a sample of one. A password with no
such shape is not found.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path


from sushicore.tools.checking.checker import Checker, Issue, run  # noqa: E402
from sushicore.tools.checking.ignored_paths import files_matching, owned_files  # noqa: E402
from sushicore.tools.checking.source_file import SourceFile, line_of, read_files  # noqa: E402
from sushicore.vendored_paths import is_vendored_path  # noqa: E402

#: The start of each token shape, as an extended regular expression git reads.
K_TOKEN_STARTS = ("gh[pousr]_", "github_pat_", "glpat-", "AKIA", "ASIA", "AIza", "xox[abeoprs]-", "sk-ant-",
                  "sk-proj-", "[sr]k_live_", "npm_", "pypi-AgE", "hf_", "SG[.]", "dop_v1_")
K_KEY_START = "PRIVATE KEY"
K_CANDIDATE = "|".join((*K_TOKEN_STARTS, K_KEY_START))
#: Each kind of token and the whole shape its issuer gives it.
K_TOKENS: dict[str, re.Pattern[str]] = {
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{82})\b"),
    "GitLab token": re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)(?!IOSFODNN7EXAMPLE)[A-Z2-7]{16}\b"),
    "Google API key": re.compile(r"\bAIza[A-Za-z0-9_-]{35}(?![A-Za-z0-9_-])"),
    "Slack token": re.compile(r"\bxox[abeoprs]-[0-9]{8,}-[A-Za-z0-9-]{16,}"),
    "Anthropic key": re.compile(r"\bsk-ant-[a-z0-9]+-[A-Za-z0-9_-]{80,}"),
    "OpenAI key": re.compile(r"\bsk-proj-[A-Za-z0-9_-]{40,}"),
    "Stripe key": re.compile(r"\b[sr]k_live_[A-Za-z0-9]{24,}\b"),
    "npm token": re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"),
    "PyPI token": re.compile(r"\bpypi-AgE[A-Za-z0-9_-]{50,}"),
    "Hugging Face token": re.compile(r"\bhf_[A-Za-z0-9]{34}\b"),
    "SendGrid key": re.compile(r"\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b"),
    "DigitalOcean token": re.compile(r"\bdop_v1_[a-f0-9]{64}\b"),
}
#: A key's opening line with key text after it; a page that names the opening line alone holds no key.
K_PRIVATE_KEY = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----(?:\s|\\[nr]|[\"'+,])*"
    r"(?:[A-Za-z-]+: [^\n]*(?:\s|\\[nr])+)*[A-Za-z0-9+/=]{32,}")


def rule_private_key(source: SourceFile) -> Iterator[Issue]:
    """Yields an issue for each private key in a file."""
    for match in K_PRIVATE_KEY.finditer(source.text):
        yield Issue(source.path, line_of(source.text, match.start()),
                    "holds a private key; take it out, and replace the key, since git keeps every version")


def rule_issued_token(source: SourceFile) -> Iterator[Issue]:
    """Yields an issue for each token of a known issuer in a file; the message never repeats the token."""
    for kind, pattern in K_TOKENS.items():
        for match in pattern.finditer(source.text):
            yield Issue(source.path, line_of(source.text, match.start()),
                        f"holds a {kind}; take it out, and revoke it, since git keeps every version")


def collect(paths: list[Path]) -> Iterable[SourceFile]:
    """Returns each file of a repository's own that holds the start of a token or of a key."""
    sources: list[SourceFile] = []
    for root in (path for path in paths if path.is_dir()):
        found = files_matching(root, K_CANDIDATE)
        if found is None:
            found = owned_files(root)
        sources += read_files(found, lambda path: not is_vendored_path(path.relative_to(root).as_posix()))
    return sources


K_CHECKER = Checker(
    description="Checks that no file holds a private key or a token with its issuer's own prefix.",
    collect=collect,
    rules={"rule_private_key": rule_private_key, "rule_issued_token": rule_issued_token},
)

if __name__ == "__main__":
    sys.exit(run(K_CHECKER))
