# sushicore.release_manifest

The file a binary install of a Sushi module carries at its root, `sushi-release.json`: its
schema, its reader and writer, the digests of the release's files and the publisher's signature.
A module's packaging writes it and SushiHub reads it, so both import it from here.

## What it owns

| Name | File | Does |
| --- | --- | --- |
| `ReleaseManifestError` | `errors.py` | The failure every function here reports as one line |
| `FileDigest` | `file_digest.py` | One file of a release: path, SHA-256, size |
| `ReleaseSigner`, `ReleaseVerifier` | `signing.py` | The interfaces of what signs and what checks |
| `ReleaseManifest`, `K_FILE_NAME`, `K_FORMAT_VERSION` | `manifest.py` | The manifest and the bytes a signature covers |
| `digest_tree`, `tree_problems` | `tree_digest.py` | Hash a tree; list the files that differ from recorded digests |
| `parse_release_manifest`, `read_release_manifest` | `reader.py` | Read a manifest of a version this module has written |
| `render_release_manifest`, `write_release_manifest` | `writer.py` | Write a manifest in the current version, through a partial file |
| `Ed25519Signer`, `Ed25519Verifier`, `generate_key_pair` | `ed25519.py` | The one kind of signer and verifier: Ed25519 |
| `seal_release`, `verify_release` | `verification.py` | Write the manifest of a tree; prove an unpacked tree is the signed one |

`ed25519.py` imports the `cryptography` package at first use; the `release` extra of SushiCore
installs it. Nothing else in the package needs it.

## The format

```json
{
  "format_version": 1,
  "product": "sushiengine",
  "version": "0.1.0",
  "platform": "windows-x64",
  "bundled": {"sushiblas": "0.3.1", "sushiruntime": "0.7.2"},
  "files": [{"path": "<path under the root>", "sha256": "<64 hex>", "size": 1234}],
  "signature": "<base64 of 64 bytes, or empty>"
}
```

`files` lists every file of the release but the manifest itself, sorted by path, with `/`
separators. The signature covers the document without its `signature` key, written with sorted
keys, no optional whitespace and ASCII escapes. An empty signature marks a development build;
`verify_release` refuses it.

| Version | What the reader does | Difference from the current one |
| --- | --- | --- |
| 1 | reads | the current version |
| any other | rejects, naming both versions | |
