# test_deps_fragment.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reading a dependency fragment, and what can be said about one entry.

The format is written by hand in several repositories, so most of what matters
is what the reader refuses and what it declines to guess.
"""

from __future__ import annotations

import pytest

from sushicore.console_memory import RecordingConsole
from sushicore.deps_fragment import (
    Dependency,
    Status,
    install_command,
    pins_at,
    read_present,
    read,
    status,
)
from sushicore.errors import ConfigError
from sushicore.fragment_types import GitPin, KeyPin
from sushicore.proc_memory import RecordingRunner


def _fragment(tmp_path, text: str):
    """Write *text* as a fragment and return its path."""
    path = tmp_path / "sushistack.deps.toml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.medium
def test_one_table_per_dependency_is_the_shape(tmp_path):
    """Each top-level table becomes a dependency keyed by its name."""
    fragment = read(_fragment(tmp_path, """
[sdl2]
description = "Audio device backend."
required = true
linux_apt = ["libsdl2-dev"]
windows_vcpkg = ["sdl2"]
"""))

    assert [d.name for d in fragment.dependencies] == ["sdl2"]
    assert fragment.dependencies[0].required is True
    assert fragment.dependencies[0].linux_apt == ["libsdl2-dev"]
    assert fragment.depends_on == []


@pytest.mark.medium
def test_the_module_table_is_metadata_rather_than_a_dependency(tmp_path):
    """[module] carries depends_on and never becomes a Dependency of its own."""
    fragment = read(_fragment(tmp_path, """
[module]
depends_on = ["sushiruntime"]

[sushisystems.sushiruntime]
version = "v1.0.0"
commit = "0123456789abcdef0123456789abcdef01234567"

[hwloc]
description = "Topology."
"""))

    assert [d.name for d in fragment.dependencies] == ["hwloc"]
    assert fragment.depends_on == ["sushiruntime"]


@pytest.mark.medium
def test_an_array_of_tables_is_refused_rather_than_skipped(tmp_path):
    """The shape that used to lose a whole fragment now names itself."""
    path = _fragment(tmp_path, '[[dependency]]\nname = "sdl2"\nrequired = true\n')

    with pytest.raises(ValueError) as caught:
        read(path)

    assert "dependency" in str(caught.value)
    assert str(path) in str(caught.value)


@pytest.mark.medium
def test_a_scalar_at_the_top_level_is_refused_too(tmp_path):
    """Any non-table top-level key is a shape the reader does not understand."""
    with pytest.raises(ValueError):
        read(_fragment(tmp_path, 'version = "1"\n\n[sdl2]\ndescription = "x"\n'))


@pytest.mark.small
def test_the_platform_decides_which_column_is_read():
    """Windows reads the vcpkg ports and every other platform reads apt."""
    dep = Dependency(name="sdl2", linux_apt=["libsdl2-dev"], windows_vcpkg=["sdl2[vulkan]"])

    assert dep.packages_for("windows") == ["sdl2[vulkan]"]
    assert dep.packages_for("linux") == ["libsdl2-dev"]


@pytest.mark.small
def test_a_dependency_with_no_package_here_is_not_applicable():
    """An entry that installs nothing on this platform is neither missing nor met."""
    dep = Dependency(name="intel-llvm", required=False)

    assert status(dep, "linux") is Status.NOT_APPLICABLE
    assert install_command(dep, "linux") is None


@pytest.mark.small
def test_a_package_nobody_can_check_is_unknown():
    """Whether a package is installed is a package manager's answer, not this one's."""
    dep = Dependency(name="sdl2", linux_apt=["libsdl2-dev"])

    assert status(dep, "linux") is Status.UNKNOWN


@pytest.mark.small
def test_a_check_command_that_passes_settles_it():
    """A declared check is the one thing this module can decide by itself."""
    dep = Dependency(name="python", check_cmd=["python", "--version"], linux_apt=["python3"])
    runner = RecordingRunner(RecordingConsole()).script(0)

    assert status(dep, "linux", runner) is Status.SATISFIED
    assert [c.argv for c in runner.commands] == [("python", "--version")]


@pytest.mark.small
def test_a_check_command_that_fails_leaves_it_unknown():
    """A failed check says the check failed, not that the package is absent."""
    dep = Dependency(name="nope", check_cmd=["nope", "--check"], linux_apt=["nope"])

    assert status(dep, "linux", RecordingRunner(RecordingConsole()).script(3)) is Status.UNKNOWN


@pytest.mark.small
def test_a_check_command_that_cannot_run_leaves_it_unknown():
    """A missing checker is not evidence about the dependency."""
    dep = Dependency(name="nope", check_cmd=["definitely-not-a-program-3f1c"],
                     linux_apt=["nope"])

    assert status(dep, "linux", RecordingRunner(RecordingConsole()).script_missing()) is Status.UNKNOWN


@pytest.mark.small
def test_the_install_command_names_apt_off_windows():
    """The caller runs it or prints it; either way it is the whole command."""
    dep = Dependency(name="sdl2", linux_apt=["libsdl2-dev"])

    assert install_command(dep, "linux") == ["sudo", "apt-get", "install", "-y", "libsdl2-dev"]


@pytest.mark.small
def test_the_install_command_names_vcpkg_on_windows():
    """The caller passes its own vcpkg, because this library knows no tree."""
    dep = Dependency(name="sdl2", windows_vcpkg=["sdl2[vulkan]"])

    assert install_command(dep, "windows", vcpkg="C:/vcpkg/vcpkg.exe",
                           triplet="x64-windows") == [
        "C:/vcpkg/vcpkg.exe", "install", "sdl2[vulkan]:x64-windows"]


@pytest.mark.small
def test_the_triplet_is_left_off_when_the_caller_pins_none():
    """A caller with no triplet gets the ports as the fragment wrote them."""
    dep = Dependency(name="sdl2", windows_vcpkg=["sdl2"])

    assert install_command(dep, "windows") == ["vcpkg", "install", "sdl2"]


K_DIGEST = "3f" * 32


@pytest.mark.medium
def test_an_entry_without_sha256_pins_nothing(tmp_path):
    """The field is optional, so every fragment written before it still reads."""
    (dep,) = read(_fragment(tmp_path, """
[cmake]
description = "Build system."
""")).dependencies

    assert dep.sha256 == {}
    assert dep.digest_for("windows") == ""


@pytest.mark.medium
def test_sha256_pins_one_digest_per_platform(tmp_path):
    """The table is keyed by platform, because each platform downloads its own file."""
    (dep,) = read(_fragment(tmp_path, f"""
[intel-llvm]
version = "nightly-1"
url = {{ windows = "https://example.invalid/w.tar.gz", linux = "https://example.invalid/l.tar.gz" }}
sha256 = {{ windows = "{K_DIGEST}", linux = "{K_DIGEST.upper()}" }}
""")).dependencies

    assert dep.digest_for("windows") == K_DIGEST
    assert dep.digest_for("linux") == K_DIGEST
    assert dep.sha256 == {"windows": K_DIGEST, "linux": K_DIGEST}


@pytest.mark.medium
def test_a_platform_the_table_leaves_out_has_no_digest(tmp_path):
    """A digest for one platform says nothing about the file another one downloads."""
    (dep,) = read(_fragment(tmp_path, f"""
[cmake]
version = "v1"
url = {{ windows = "https://example.invalid/c.zip" }}
sha256 = {{ windows = "{K_DIGEST}" }}
""")).dependencies

    assert dep.digest_for("linux") == ""
    assert dep.download_for("linux") is None


@pytest.mark.parametrize("value", [
    f'"{K_DIGEST}"',
    '{ windows = "abc123" }',
    f'{{ windows = "{"zz" * 32}" }}',
    '{ windows = 7 }',
    f'{{ macos = "{K_DIGEST}" }}',
])
@pytest.mark.medium
def test_a_sha256_that_cannot_pin_a_file_is_refused(tmp_path, value):
    """A digest the reader cannot use is named, because dropping it leaves a download unchecked."""
    path = _fragment(tmp_path, f"""
[cmake]
sha256 = {value}
""")

    with pytest.raises(ValueError) as refused:
        read(path)

    assert "cmake" in str(refused.value) and "sha256" in str(refused.value)


@pytest.mark.medium
def test_a_whole_download_is_read_for_each_platform(tmp_path):
    """version, url and sha256 together pin one file per platform, named by the entry."""
    (dep,) = read(_fragment(tmp_path, f"""
[cmake]
version = "v4.5.0"
url = {{ windows = "https://example.invalid/c.zip" }}
sha256 = {{ windows = "{K_DIGEST}" }}
""")).dependencies

    download = dep.download_for("windows")
    assert (download.name, download.version, download.url, download.sha256) == (
        "cmake", "v4.5.0", "https://example.invalid/c.zip", K_DIGEST)


K_PARTIAL_DOWNLOADS = [
    f'url = {{ windows = "https://example.invalid/c.zip" }}\nsha256 = {{ windows = "{K_DIGEST}" }}',
    f'version = "v1"\nsha256 = {{ windows = "{K_DIGEST}" }}',
    'version = "v1"\nurl = { windows = "https://example.invalid/c.zip" }',
    f'sha256 = {{ windows = "{K_DIGEST}" }}',
    f'version = ""\nurl = {{ windows = "https://example.invalid/c.zip" }}\n'
    f'sha256 = {{ windows = "{K_DIGEST}" }}',
    f'version = "v1"\nurl = {{ linux = "https://example.invalid/c.zip" }}\n'
    f'sha256 = {{ windows = "{K_DIGEST}" }}',
]


@pytest.mark.parametrize("keys", K_PARTIAL_DOWNLOADS)
@pytest.mark.medium
def test_a_download_missing_one_of_its_three_keys_is_refused_by_name(tmp_path, keys):
    """A half-pinned download is named, because the installer would fetch it unchecked."""
    path = _fragment(tmp_path, f"[cmake]\n{keys}\n")

    with pytest.raises(ValueError) as refused:
        read(path)

    assert "'cmake'" in str(refused.value)


@pytest.mark.parametrize("value", [
    '"https://example.invalid/c.zip"',
    '{ windows = 7 }',
    '{ windows = "http://example.invalid/c.zip" }',
    '{ macos = "https://example.invalid/c.zip" }',
])
@pytest.mark.medium
def test_a_url_that_cannot_address_a_file_is_refused(tmp_path, value):
    """A url that is not a table of platform to https address is refused, naming the entry."""
    path = _fragment(tmp_path, f"[cmake]\nurl = {value}\n")

    with pytest.raises(ValueError) as refused:
        read(path)

    assert "cmake" in str(refused.value) and "url" in str(refused.value)


@pytest.mark.medium
def test_a_sushi_pin_is_read_with_its_tag_and_commit(tmp_path):
    """[sushisystems.<name>] carries a release tag and the full commit, in lower case."""
    fragment = read(_fragment(tmp_path, """
[module]
depends_on = ["sushilog"]

[sushisystems.sushilog]
version = "v1.0.0"
commit = "0123456789ABCDEF0123456789ABCDEF01234567"
"""))

    assert [(p.name, p.version, p.commit) for p in fragment.pins] == [
        ("sushilog", "v1.0.0", "0123456789abcdef0123456789abcdef01234567")]
    assert fragment.dependencies == []


@pytest.mark.medium
def test_the_deprecated_sushi_table_reads_with_a_warning(tmp_path):
    """[sushi.<name>] reads the same pins and warns that the table is now [sushisystems.<name>]."""
    path = _fragment(tmp_path, f"""
[module]
depends_on = ["sushilog"]

[sushi.sushilog]
version = "v1.0.0"
commit = "{"0" * 40}"
""")

    with pytest.warns(DeprecationWarning, match=r"\[sushisystems\.<name>\]"):
        fragment = read(path)

    assert [(p.name, p.version) for p in fragment.pins] == [("sushilog", "v1.0.0")]


@pytest.mark.medium
def test_pins_under_both_table_names_are_refused(tmp_path):
    """A file keeps its pins under one table name."""
    text = f"""
[module]
depends_on = ["sushilog"]

[sushisystems.sushilog]
version = "v1.0.0"
commit = "{"0" * 40}"

[sushi.sushilog]
version = "v1.0.0"
commit = "{"0" * 40}"
"""

    with pytest.raises(ValueError, match="both"):
        read(_fragment(tmp_path, text))


@pytest.mark.medium
def test_a_module_in_depends_on_may_go_unpinned(tmp_path):
    """A module depends_on names without a pin reads, with no pin."""
    fragment = read(_fragment(tmp_path, '[module]\ndepends_on = ["sushilog"]\n'))
    assert fragment.depends_on == ["sushilog"] and fragment.pins == []


@pytest.mark.medium
def test_a_pin_not_in_depends_on_is_refused(tmp_path):
    """A pin names a module depends_on lists."""
    text = f'[sushisystems.sushilog]\nversion = "v1.0.0"\ncommit = "0123456789abcdef0123456789abcdef01234567"\n'
    with pytest.raises(ValueError, match="which depends_on does not name"):
        read(_fragment(tmp_path, text))


@pytest.mark.parametrize("table, expected", [
    ('commit = "0123456789abcdef0123456789abcdef01234567"', "no version"),
    ('version = "v1.0.0"\ncommit = "abc"', "full 40-hex hash"),
])
@pytest.mark.medium
def test_a_malformed_pin_is_refused(tmp_path, table, expected):
    """A pin without a tag or with a short commit names what is wrong."""
    text = f'[module]\ndepends_on = ["sushilog"]\n[sushisystems.sushilog]\n{table}\n'
    with pytest.raises(ValueError, match=expected):
        read(_fragment(tmp_path, text))


@pytest.mark.medium
def test_an_absent_fragment_reads_as_none_with_no_pins(tmp_path):
    """A checkout with no fragment has no fragment and no pins."""
    assert read_present(tmp_path / "absent.toml") is None
    assert pins_at(tmp_path / "absent.toml") == []


@pytest.mark.medium
def test_the_module_table_names_the_cli_and_the_package_exclusions(tmp_path):
    """The cli command, the package exclusions and the variables of a library read from [module]."""
    text = ('[module]\ncli = "sr"\npackage_exclude = ["bench/", "*.txt"]\n'
            'build_environment = ["SR_AMD_ARCH"]\n')
    fragment = read(_fragment(tmp_path, text))
    assert (fragment.cli, fragment.package_exclude) == ("sr", ["bench/", "*.txt"])
    assert fragment.build_environment == ["SR_AMD_ARCH"]


@pytest.mark.medium
def test_a_module_table_without_the_keys_reads_them_empty(tmp_path):
    """A fragment that names no cli and no exclusions reads empty values."""
    fragment = read(_fragment(tmp_path, '[module]\ndepends_on = []\n'))
    assert (fragment.cli, fragment.package_exclude) == ("", [])


@pytest.mark.parametrize("line, expected", [
    ("cli = 3", "cli is a int"),
    ('package_exclude = "docs"', "package_exclude"),
    ("package_exclude = [1]", "package_exclude"),
    ('build_environment = "SR_AMD_ARCH"', "build_environment"),
])
@pytest.mark.medium
def test_a_malformed_cli_or_exclusion_is_refused(tmp_path, line, expected):
    """A cli that is not a string and an exclusion that is not a list of strings raise."""
    with pytest.raises(ValueError, match=expected):
        read(_fragment(tmp_path, f"[module]\n{line}\n"))


K_COMMIT = "7677cf6eefd8ab46d66168cd07ab042109448124"
K_FINGERPRINT = "E9BF0AFC46D6E8B7DA5882F1BAC6F0C353D04109"


@pytest.mark.medium
def test_ref_and_commit_pin_a_clone_in_lower_case(tmp_path):
    """Check that an entry's ref and commit read as one git pin, the hash in lower case."""
    (dep,) = read(_fragment(tmp_path, f"""
        [acpp]
        ref = "v24.10.0"
        commit = "{K_COMMIT.upper()}"
    """)).dependencies
    assert dep.git_pin() == GitPin("acpp", "v24.10.0", K_COMMIT)


@pytest.mark.medium
def test_an_entry_without_a_commit_pins_no_clone(tmp_path):
    """Check that an entry with no commit has no git pin."""
    (dep,) = read(_fragment(tmp_path, '[sdl2]\ndescription = "x"\n')).dependencies
    assert dep.git_pin() is None


@pytest.mark.medium
@pytest.mark.parametrize("commit", ["v24.10.0", "7677cf6", "z" * 40, K_COMMIT + "a"])
def test_a_commit_that_is_not_forty_hex_digits_is_refused(tmp_path, commit):
    """Check that a branch name, an abbreviation or a long string is not a commit."""
    with pytest.raises(ConfigError, match="40-hex"):
        read(_fragment(tmp_path, f'[acpp]\nref = "x"\ncommit = "{commit}"\n'))


@pytest.mark.medium
@pytest.mark.parametrize("body", [f'commit = "{K_COMMIT}"', 'ref = "v1"'],
                         ids=["commit alone", "ref alone"])
def test_a_commit_and_its_ref_come_together(tmp_path, body):
    """Check that a clone pin declares both its ref and its commit."""
    with pytest.raises(ConfigError, match="ref and commit together"):
        read(_fragment(tmp_path, f"[acpp]\n{body}\n"))


@pytest.mark.medium
def test_a_fingerprint_reads_without_spaces_in_lower_case(tmp_path):
    """Check that a fingerprint written in groups reads as one 40-hex key pin."""
    grouped = " ".join(K_FINGERPRINT[i:i + 4] for i in range(0, 40, 4))
    (dep,) = read(_fragment(tmp_path, f'[key]\nfingerprint = "{grouped}"\n')).dependencies
    assert dep.key_pin() == KeyPin("key", K_FINGERPRINT.lower())


@pytest.mark.medium
@pytest.mark.parametrize("fingerprint", ["BAC6F0C353D04109", "z" * 40])
def test_a_short_or_malformed_fingerprint_is_refused(tmp_path, fingerprint):
    """Check that a key id or a non-hex fingerprint is not a pin."""
    with pytest.raises(ConfigError, match="fingerprint"):
        read(_fragment(tmp_path, f'[key]\nfingerprint = "{fingerprint}"\n'))
