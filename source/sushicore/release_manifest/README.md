# sushicore.release_manifest

The file a binary install of a Sushi module carries at its root, `sushi-release.json`: its
schema, its reader and writer, the digests of the release's files and the publisher's signature.
A module's packaging writes it and SushiHub reads it, so both import it from here.

## What it owns

| Name | File | Does |
| --- | --- | --- |
| `ReleaseManifestError`, `ReleaseRefusal`, `FileProblem`, `FileDifference` | `errors.py` | The failure every function here reports as one line; a refusal of `verify_release` also carries its reason and the files that differ |
| `FileDigest` | `file_digest.py` | One file of a release: path, SHA-256, size |
| `ReleaseSigner`, `ReleaseVerifier` | `signing.py` | The interfaces of what signs and what checks |
| `ReleaseManifest`, `K_FILE_NAME`, `K_FORMAT_VERSION` | `manifest.py` | The manifest and the bytes a signature covers |
| `digest_tree`, `tree_differences`, `tree_problems` | `tree_digest.py` | Hash a tree; list the files that differ from recorded digests, as records or as lines |
| `InstallAdditions` | `install_additions.py` | The exact files and whole folders a placed install may hold beyond its manifest |
| `parse_release_manifest`, `read_release_manifest` | `reader.py` | Read a manifest of a version this module has written |
| `render_release_manifest`, `write_release_manifest` | `writer.py` | Write a manifest in the current version, through a partial file |
| `Ed25519Signer`, `Ed25519Verifier`, `generate_key_pair` | `ed25519.py` | The one kind of signer and verifier: Ed25519 |
| `seal_release`, `verify_release` | `verification.py` | Write the manifest of a tree; prove an unpacked or placed tree is the signed one |

`ed25519.py` imports the `cryptography` package at first use; the `release` extra of SushiCore
installs it. Without it, a signer or verifier given a key of the right length raises `ReleaseManifestError`
naming the extra. Nothing else in the package needs it.

## Verifying a release

`verify_release(root, verifier)` checks the signature, then compares every file under `root` with
the manifest. A file the manifest names must be present with its size and digest; any other file
refuses the tree. The refusal's `reason` is a `ReleaseRefusal`, its `problems` lists each
`FileProblem` (relative path and `FileDifference`), and its text names neither `root` nor any
absolute path, so a caller that verified a staging folder names the release itself.

A placed install holds files its release did not seal, such as a licence written beside the
manifest and folders a program writes while it runs. The publisher names the ones it knows when
it seals: `seal_release(..., additions=InstallAdditions(...))` writes them under `install_additions`
in the manifest, inside the signed payload, and `verify_release` applies them once the signature
holds. A caller may name more:

```python
verify_release(root, verifier, additions=InstallAdditions(
    files=frozenset({"sushi-licence.jwt"}), folders=frozenset({"local", "logs"})))
```

`files` are exact paths and `folders` excuse every file below them; neither takes a glob, `.`,
`..` or a drive. An addition excuses only a file the manifest does not name, so a sealed file
that changed or went missing is refused wherever it lies, and `logs.txt` beside an allowed
`logs` folder is refused as unnamed.

`covers(path)` reports whether one path is an addition, and `is_empty()` whether the value
names no file and no folder; a manifest with empty additions writes no `install_additions` key.

## The format

```json
{
  "format_version": 1,
  "product": "sushiengine",
  "version": "0.1.0",
  "platform": "windows-x64",
  "bundled": {"sushiblas": "0.3.1", "sushiruntime": "0.7.2"},
  "files": [{"path": "<path under the root>", "sha256": "<64 hex>", "size": 1234}],
  "install_additions": {"files": ["sushi-licence.jwt"], "folders": ["local"]},
  "signature": "<base64 of 64 bytes, or empty>"
}
```

`install_additions` is optional and written only when it names something. A manifest without it
reads as no additions, and its signed payload is the one it had before the key existed, so a
release sealed earlier still verifies. A reader that predates the key ignores it, then computes a
payload without it and refuses the signature of a release that carries it. `files` are exact
paths and `folders` whole folders under the root, with the rules of `InstallAdditions`; the
reader refuses anything else under the key.

`files` lists every file of the release but the manifest itself, sorted by path, with `/`
separators. The signature covers the document without its `signature` key, written with sorted
keys, no optional whitespace and ASCII escapes. An empty signature marks a development build;
`verify_release` refuses it.

| Version | What the reader does | Difference from the current one |
| --- | --- | --- |
| 1 | reads | the current version; `install_additions` is an optional key of it |
| any other | rejects, naming both versions | |
