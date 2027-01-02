# deps_fragment.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads a `sushistack.deps.toml` fragment and reports what a repository needs.

The reasoning is in the overview document in the version history, section `deps_fragment`.
"""

from __future__ import annotations

import re
import tomllib
import warnings
from pathlib import Path

from .errors import ConfigError, SushiCoreError
from .fragment_types import (  # noqa: F401  re-exported: callers import these from here
    WINDOWS,
    Dependency,
    Download,
    Fragment,
    Status,
    SushiPin,
)
from .proc import CommandRunner
from .quiet_runner import quiet_runner


class ModuleCycleError(SushiCoreError, ValueError):
    """Reports modules whose dependencies form a cycle."""


#: Reserved table name carrying module metadata rather than a dependency.
MODULE_TABLE = "module"

#: Reserved table holding one ``[sushisystems.<name>]`` pin per Sushi library the module links.
SUSHI_TABLE = "sushisystems"

#: The table's deprecated name, read as :data:`SUSHI_TABLE` with a ``DeprecationWarning``.
K_DEPRECATED_SUSHI_TABLE = "sushi"

#: Allowed values of ``[module].abi``.
K_MODULE_ABIS = ("cpp", "c")

#: The shape of a full git commit hash.
K_COMMIT_HEX = re.compile(r"[0-9a-f]{40}")

#: The platforms a ``sha256`` table may pin a download for.
K_DIGEST_PLATFORMS = (WINDOWS, "linux")

#: The shape of a full key fingerprint written as hex.
K_FINGERPRINT_HEX = re.compile(r"[0-9a-f]{40}")

#: The shape of a SHA-256 written as hex.
K_SHA256_HEX = re.compile(r"[0-9a-f]{64}")


def read(path: Path) -> Fragment:
    """Read the fragment at *path*, a ``sushistack.deps.toml`` file.

    Returns:
        Its dependencies in file order, and the modules its ``[module]`` table builds on.

    Raises:
        ConfigError: A top-level key is not a table, an entry's ``version``, ``url`` or
            ``sha256`` is malformed or incomplete, a pin is malformed, or ``[module]`` is.
    """
    with path.open("rb") as handle:
        document = tomllib.load(handle)

    depends_on: list[str] = []
    cli = ""
    package_exclude: list[str] = []
    abi = "cpp"
    own_toolchain = False
    build_environment: list[str] = []
    pins: list[SushiPin] = []
    dependencies: list[Dependency] = []
    if SUSHI_TABLE in document and K_DEPRECATED_SUSHI_TABLE in document:
        raise ConfigError(
            f"{path}: the pins sit under both [{SUSHI_TABLE}.<name>] and "
            f"[{K_DEPRECATED_SUSHI_TABLE}.<name>]; keep [{SUSHI_TABLE}.<name>] alone.")
    for name, table in document.items():
        if not isinstance(table, dict):
            raise ConfigError(
                f"{path}: '{name}' is a {type(table).__name__}, and a fragment declares one "
                f"table per dependency. An array of [[{name}]] tables reads as a list here, "
                f"and a reader that skips it loses everything the file declared.")
        if name == MODULE_TABLE:
            depends_on = [str(module) for module in table.get("depends_on", [])]
            cli = _read_text(path, "cli", table.get("cli", ""))
            package_exclude = _read_texts(path, "package_exclude", table.get("package_exclude", []))
            build_environment = _read_texts(path, "build_environment",
                                            table.get("build_environment", []))
            abi = _read_abi(path, table.get("abi", "cpp"))
            own_toolchain = _read_bool(path, "own_toolchain", table.get("own_toolchain", False))
            if own_toolchain and abi != "c":
                raise ConfigError(
                    f"{path}: [module].own_toolchain = true requires [module].abi = \"c\"; "
                    "a C++ ABI library must share its consumer's compiler.")
            continue
        if name in (SUSHI_TABLE, K_DEPRECATED_SUSHI_TABLE):
            if name == K_DEPRECATED_SUSHI_TABLE:
                warnings.warn(
                    f"{path}: [{K_DEPRECATED_SUSHI_TABLE}.<name>] is deprecated; rename the pin "
                    f"tables [{SUSHI_TABLE}.<name>].", DeprecationWarning, stacklevel=2)
            pins = [_read_pin(path, pin_name, pin) for pin_name, pin in table.items()]
            continue
        dependencies.append(Dependency(
            name=name,
            description=str(table.get("description", "")),
            required=bool(table.get("required", True)),
            gpu_only=bool(table.get("gpu_only", False)),
            linux_apt=[str(p) for p in table.get("linux_apt", [])],
            windows_vcpkg=[str(p) for p in table.get("windows_vcpkg", [])],
            check_cmd=[str(part) for part in table.get("check_cmd", [])],
            provides=str(table.get("provides", "")),
            sha256=_read_digests(path, name, table.get("sha256", {})),
            version=_read_version(path, name, table.get("version", "")),
            url=_read_urls(path, name, table.get("url", {})),
            ref=_read_ref(path, name, table.get("ref", "")),
            commit=_read_commit(path, name, table.get("commit", "")),
            fingerprint=_read_fingerprint(path, name, table.get("fingerprint", "")),
        ))
        _require_whole_download(path, dependencies[-1], table)
        _require_whole_git_pin(path, dependencies[-1])
    _match_pins(path, depends_on, pins)
    return Fragment(dependencies, depends_on, pins, cli, package_exclude, abi, own_toolchain,
                    build_environment)


def read_present(path: Path) -> Fragment | None:
    """Read the fragment at *path*, or return None when there is no file there.

    Raises:
        ConfigError: As :func:`read`.
    """
    return read(path) if path.is_file() else None


def pins_at(path: Path) -> list[SushiPin]:
    """Return the pins of the fragment at *path*, none when there is no file there.

    Raises:
        ConfigError: As :func:`read`.
    """
    fragment = read_present(path)
    return fragment.pins if fragment is not None else []


def _read_pin(path: Path, name: str, value: object) -> SushiPin:
    """Return the pin ``[sushisystems.<name>]`` declares.

    Raises:
        ConfigError: *value* is not a table, ``version`` is empty, or ``commit`` is
            not 40 hex digits.
    """
    if not isinstance(value, dict):
        raise ConfigError(
            f"{path}: {SUSHI_TABLE}.{name} is a {type(value).__name__}, and it is a table such as "
            f"{{ version = \"v1.0.0\", commit = \"<40 hex digits>\" }}.")
    version = value.get("version", "")
    commit = value.get("commit", "")
    if not isinstance(version, str) or not version:
        raise ConfigError(
            f"{path}: {SUSHI_TABLE}.{name} has no version; it is the release tag to fetch.")
    if not isinstance(commit, str) or not K_COMMIT_HEX.fullmatch(commit.lower()):
        raise ConfigError(
            f"{path}: commit of {SUSHI_TABLE}.{name} is {commit!r}, and a commit is the full "
            f"40-hex hash the tag {version} points at.")
    return SushiPin(name, version, commit.lower())


def _read_text(path: Path, key: str, value: object) -> str:
    """Return the string a ``[module]`` key holds.

    Raises:
        ConfigError: *value* is not a string.
    """
    if not isinstance(value, str):
        raise ConfigError(
            f"{path}: [{MODULE_TABLE}] {key} is a {type(value).__name__}, and it is a string.")
    return value


def _read_texts(path: Path, key: str, value: object) -> list[str]:
    """Return the list of strings a ``[module]`` key holds.

    Raises:
        ConfigError: *value* is not a list of strings.
    """
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(
            f"{path}: [{MODULE_TABLE}] {key} is {value!r}, and it is a list of strings.")
    return list(value)


def _match_pins(path: Path, depends_on: list[str], pins: list[SushiPin]) -> None:
    """Check that every pin names a module in *depends_on*.

    Raises:
        ConfigError: A pin names a module *depends_on* does not; the message names it.
    """
    unlisted = sorted({pin.name for pin in pins} - set(depends_on))
    if unlisted:
        raise ConfigError(
            f"{path}: [{SUSHI_TABLE}.<name>] pins {', '.join(unlisted)}, which depends_on does not "
            f"name; add it to depends_on or remove the pin.")


def _read_abi(path: Path, value: object) -> str:
    """Return ``[module].abi`` after validating it is ``"cpp"`` or ``"c"``."""
    if not isinstance(value, str) or value not in K_MODULE_ABIS:
        raise ConfigError(
            f"{path}: [module].abi is {value!r}; expected one of {', '.join(K_MODULE_ABIS)}.")
    return value


def _read_bool(path: Path, field: str, value: object) -> bool:
    """Return a boolean field of ``[module]``."""
    if not isinstance(value, bool):
        raise ConfigError(
            f"{path}: [module].{field} is a {type(value).__name__}, and it is a boolean.")
    return value


def _read_digests(path: Path, name: str, value: object) -> dict[str, str]:
    """Return the ``sha256`` table of the entry *name* with each digest in lower case.

    Raises:
        ConfigError: *value* is not a table, names a platform outside
            :data:`K_DIGEST_PLATFORMS`, or holds something other than 64 hex digits.
    """
    if not isinstance(value, dict):
        raise ConfigError(
            f"{path}: sha256 of '{name}' is a {type(value).__name__}, and it is a table "
            f"of platform to digest, such as {{ windows = \"<64 hex digits>\" }}.")
    digests: dict[str, str] = {}
    for platform, digest in value.items():
        if platform not in K_DIGEST_PLATFORMS:
            raise ConfigError(
                f"{path}: sha256 of '{name}' names the platform '{platform}'; "
                f"the platforms are {', '.join(K_DIGEST_PLATFORMS)}.")
        if not isinstance(digest, str) or not K_SHA256_HEX.fullmatch(digest.lower()):
            raise ConfigError(
                f"{path}: sha256 of '{name}' for {platform} is {digest!r}, "
                f"and a SHA-256 is 64 hex digits.")
        digests[platform] = digest.lower()
    return digests


def _read_version(path: Path, name: str, value: object) -> str:
    """Return the ``version`` of the entry *name*.

    Raises:
        ConfigError: *value* is not a string.
    """
    if not isinstance(value, str):
        raise ConfigError(
            f"{path}: version of '{name}' is a {type(value).__name__}, and it is a string.")
    return value


def _read_urls(path: Path, name: str, value: object) -> dict[str, str]:
    """Return the ``url`` table of the entry *name*.

    Raises:
        ConfigError: *value* is not a table, names a platform outside
            :data:`K_DIGEST_PLATFORMS`, or holds something other than a non-empty string.
    """
    if not isinstance(value, dict):
        raise ConfigError(
            f"{path}: url of '{name}' is a {type(value).__name__}, and it is a table "
            f"of platform to address, such as {{ windows = \"https://...\" }}.")
    for platform, address in value.items():
        if platform not in K_DIGEST_PLATFORMS:
            raise ConfigError(
                f"{path}: url of '{name}' names the platform '{platform}'; "
                f"the platforms are {', '.join(K_DIGEST_PLATFORMS)}.")
        if not isinstance(address, str) or not address.startswith("https://"):
            raise ConfigError(
                f"{path}: url of '{name}' for {platform} is {address!r}, "
                f"and it is an https address.")
    return dict(value)


def _read_ref(path: Path, name: str, value: object) -> str:
    """Return the ``ref`` of the entry *name*.

    Raises:
        ConfigError: *value* is not a string.
    """
    if not isinstance(value, str):
        raise ConfigError(
            f"{path}: ref of '{name}' is a {type(value).__name__}, and it is a string.")
    return value


def _read_commit(path: Path, name: str, value: object) -> str:
    """Return the ``commit`` of the entry *name* in lower case.

    Raises:
        ConfigError: *value* is not 40 hex digits.
    """
    if value == "":
        return ""
    if not isinstance(value, str) or not K_COMMIT_HEX.fullmatch(value.lower()):
        raise ConfigError(
            f"{path}: commit of '{name}' is {value!r}, and a commit is the full 40-hex hash.")
    return value.lower()


def _read_fingerprint(path: Path, name: str, value: object) -> str:
    """Return the ``fingerprint`` of the entry *name* in lower case, without spaces.

    Raises:
        ConfigError: *value* is not 40 hex digits once its spaces are removed.
    """
    if value == "":
        return ""
    squeezed = value.replace(" ", "").lower() if isinstance(value, str) else ""
    if not K_FINGERPRINT_HEX.fullmatch(squeezed):
        raise ConfigError(
            f"{path}: fingerprint of '{name}' is {value!r}, "
            f"and a fingerprint is the full 40-hex digits.")
    return squeezed


def _require_whole_git_pin(path: Path, dep: Dependency) -> None:
    """Check that an entry pinning a commit names the ref it came from.

    Raises:
        ConfigError: *dep* declares a ``commit`` with no ``ref``, or a ``ref`` with no ``commit``.
    """
    if bool(dep.commit) != bool(dep.ref):
        absent = "ref" if dep.commit else "commit"
        raise ConfigError(
            f"{path}: git pin '{dep.name}' lacks {absent}; a clone declares ref and commit together.")


def _require_whole_download(path: Path, dep: Dependency, table: dict) -> None:
    """Check that an entry declaring part of a download declares all of it.

    Raises:
        ConfigError: *dep* declares some of ``version``, ``url`` and ``sha256`` and not the
            rest, or its ``url`` and ``sha256`` name different platforms.
    """
    declared = [key for key in ("version", "url", "sha256") if key in table]
    if not declared:
        return
    missing = [key for key in ("version", "url", "sha256") if key not in table]
    if missing or not dep.version or not dep.url or not dep.sha256:
        absent = missing or [key for key in declared if not getattr(dep, key)]
        raise ConfigError(
            f"{path}: download '{dep.name}' lacks {' and '.join(absent)}; a download "
            f"declares version, url and sha256 together.")
    if set(dep.url) != set(dep.sha256):
        raise ConfigError(
            f"{path}: download '{dep.name}' has url for {', '.join(sorted(dep.url))} but "
            f"sha256 for {', '.join(sorted(dep.sha256))}; each platform needs both.")


def status(dep: Dependency, platform: str, runner: CommandRunner | None = None) -> Status:
    """Report what is known about *dep* on this machine.

    A ``check_cmd`` that exits 0 settles it. Without one, an entry naming no package for
    *platform* has nothing to install and the rest is unknown here.

    Args:
        platform: ``"windows"`` or anything else, which means the apt column.
        runner: Runs the check command; the real one when None.
    """
    if dep.check_cmd:
        try:
            code, _, _ = (runner if runner is not None else quiet_runner()).capture(dep.check_cmd)
        except OSError:
            return Status.UNKNOWN
        return Status.SATISFIED if code == 0 else Status.UNKNOWN
    if not dep.packages_for(platform):
        return Status.NOT_APPLICABLE
    return Status.UNKNOWN


def install_command(dep: Dependency, platform: str, *, vcpkg: str = "vcpkg",
                    triplet: str = "") -> list[str] | None:
    """The command that installs *dep*, or None when it names no package.

    The caller runs it, or prints it and stops. Nothing here runs anything.

    Args:
        platform: ``"windows"`` or anything else, which means apt.
        vcpkg: The vcpkg executable to name on Windows.
        triplet: The vcpkg triplet to append to each port, when the caller pins one.
    """
    packages = dep.packages_for(platform)
    if not packages:
        return None
    if platform == WINDOWS:
        ports = [f"{p}:{triplet}" if triplet else p for p in packages]
        return [vcpkg, "install", *ports]
    return ["sudo", "apt-get", "install", "-y", *packages]
