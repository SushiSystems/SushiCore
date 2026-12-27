# Docs bundle

**Status:** Shipped — 2026-12-27
**About:** The archive a repository publishes its manual and API reference with, and the producer that writes it
**Modules:** `source/sushicore/docs_bundle`

## Problem

`docs.sushisystems.io` publishes the manuals of several repositories, some of them closed. A site that
read each repository's `docs/` would break with every change of a layout or of an API generator, and
could show a page nobody meant to publish.

## Solution

Each repository names in `docs/publish.toml` what it publishes, and one shared producer writes that
into an archive with a manifest. The site reads the manifest alone. The format and the commands are in
[DOCS_BUNDLE.md](../../reference/DOCS_BUNDLE.md).

## Literature review

None.

## Design

- **The publish list is strict.** An unknown key, or an exclusion that names no page, stops the
  producer. A misspelt exclusion would otherwise publish the page it meant to hide. Exclusions are
  compared with the pages found and not with the disk, whose names may ignore case.
- **A broken link stops the producer** with the page and the line. A link written with a backslash is
  refused, since on Windows it could carry a file from a folder that is not published.
- **The same files give the same bytes.** Member names are sorted and times, owners and modes fixed,
  so the site can pin a bundle by its SHA-256.
- **The CLI passes callables** for the project root and the API build. A CLI finds its project when a
  command runs, so its help works outside a checkout.
- **A closed repository embeds no source.** Doxygen's `XML_PROGRAMLISTING` puts the text of every
  input header into the XML, so SushiEngine sets it to `NO`.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | The producer, its command group and the format of the archive. Accepted when the bundle of SushiRuntime holds the fields of the reference page, and a page that links to a missing file stops the command with its path and line. | verified |

Phase 1 rests on the run of 2026-10-07: SushiRuntime's bundle for 1.0.0 held 8 pages and 96 files of
the API, a second run gave the same SHA-256, and a link to a missing page ended the command with exit
code 1, the page and the line.

## Open questions

- **Uncommitted changes.** The producer bundles the files on disk and records the checked-out commit,
  so a changed checkout gives a bundle its commit does not describe. Whether it should refuse then is
  the owner's decision.
- **A failure while packing** leaves a truncated archive under its final name, because
  `write_archive` writes in place.
- **A symbolic link** inside a published folder that points outside it is followed. No test shows it.
