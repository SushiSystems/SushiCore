# SushiCore manual

Every document of this repository outside the agent work folders and the archive is reachable
from this page. The front door is [`README.md`](../README.md).

## Getting started

| Document | Holds |
| --- | --- |
| [Installing](getting_started/INSTALL.md) | The package, its extras, and how to run the tests and the checkers |

## Architecture

| Document | Holds |
| --- | --- |
| [Overview](architecture/OVERVIEW.md) | What each module of the package owns and which way the imports point |
| [Build trees and the memory gate](architecture/BUILD_TREES.md) | Which tree a build uses, what refuses it, and how many compiles run at once |
| [The SYCL toolchains](architecture/SYCL_TOOLCHAINS.md) | What a build is told about each toolchain: its compiler, its environment and its sanitizer flags |

## Guides

| Document | Holds |
| --- | --- |
| [CLI integration](guides/CLI_INTEGRATION.md) | How a Sushi CLI builds its console and registers the shared surfaces |
| [Command line interface](guides/COMMAND_LINE_INTERFACE.md) | The canonical verbs, panels and flags every Sushi CLI shares, which each CLI's own guide follows |
| [FAQ](guides/FAQ.md) | The questions a newcomer asks, each answered from this manual |

## Reference

| Document | Holds |
| --- | --- |
| [Command surface](reference/COMMAND_SURFACE.md) | The commands, options and exit codes every Sushi CLI shares, `--version` and `--describe` among them |
| [Configuration](reference/CONFIGURATION.md) | The `[cli]` table, its precedence and the environment variables the package reads |
| [Dependency fragment](reference/DEPENDENCY_FRAGMENT.md) | The keys of a `sushistack.deps.toml` entry, the pinned SHA-256 among them, and the `[sushi.<name>]` pins of the Sushi libraries a module links |
| [JSON events](reference/JSON_EVENTS.md) | The event stream a console writes in machine mode |
| [Backlog](reference/BACKLOG.md) | The store of remaining work and known issues in `docs/backlog/`, the order of `next` and the `backlog` commands |
| [Shared tools](../source/sushicore/tools/README.md) | `python -m sushicore.tools`: the checkers every repository runs, and its git hooks |
| [Hardware report](reference/HARDWARE_REPORT.md) | The files a benchmark program and a machine's report are written in, the suite file of a kit, and the names of the measured properties |
| [Design topics](reference/DESIGN.md) | One topic per subject and one owner per module, and the `design` commands |
| [Documentation bundle](reference/DOCS_BUNDLE.md) | The archive a repository publishes to the documentation site, its `bundle.json` and `docs/publish.toml` |
| [Changelog](reference/CHANGELOG.md) | What changed, by release |
| [Glossary](reference/GLOSSARY.md) | The words these documents use |
| [Known issues](backlog/README.md) | Defects that are recorded and not yet fixed |

## Module READMEs

| Module | Holds |
| --- | --- |
| [`sushicore/provision`](../source/sushicore/provision/README.md) | The dependency root, `setup`, `doctor`, `link` and `unlink` |
| [`sushicore/build_purpose`](../source/sushicore/build_purpose/README.md) | What a build is made for, `--runs-on` and the switch a project reads |
| [`sushicore/devices`](../source/sushicore/devices/README.md) | The choice of a machine's devices, the format of `devices.txt` and its samples |
| [`sushicore/ui`](../source/sushicore/ui/README.md) | The terminal components and the table |
| [`sushicore/help`](../source/sushicore/help/README.md) | The help screen |
| [`sushicore/hardware_report`](../source/sushicore/hardware_report/README.md) | The `report` command group: measuring a machine's devices, the kit, the judging rules and the page |
| [`sushicore/map`](../source/sushicore/map/README.md) | The dependency map of a repository: its commands, its rules, its window and its limits |

## Design

| Document | Holds |
| --- | --- |
| [Design map](design/README.md) | Which design document covers which topic |
| [Remaining work](backlog/README.md) | The backlog |

## Changing this repository

| Document | Holds |
| --- | --- |
| [Contributing](CONTRIBUTING.md) | How a change lands and what it must carry |
| [Documentation style guide](DOCUMENTATION_STYLE_GUIDE.md) | How prose is written here |
| [Agent instructions](../AGENTS.md) | The agent instruction file at the repository root; see [Known issues](backlog/README.md) |

The folders left under `agent/` date from before designs were written into their topics, and no new
one is opened. Finished material is under `archive/` and is not edited.
