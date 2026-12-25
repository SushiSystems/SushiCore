# Frequently asked questions

Short answers for someone who uses or extends a Sushi command-line tool and meets SushiCore for
the first time.

## What is SushiCore?

SushiCore is the Python library behind the Sushi developer command lines, such as `hub` and `sr`.
It finds a workspace, loads TOML configuration, prints to a terminal or as JSON, draws help
screens, drives CMake and CTest, and provisions build dependencies. You import it; it installs no
command of its own. The [architecture overview](../architecture/OVERVIEW.md) lists what each
module owns.

## How does it relate to the other Sushi Systems tools?

The Sushi command lines share SushiCore for their console, configuration and common commands,
while each keeps its own settings and build policy. When a project links Sushi libraries such as
SushiRuntime, SushiCore builds each one through that library's own command line and reuses the
built package until its inputs change. See
[the provisioning README](../../source/sushicore/provision/README.md).

## What do I need to run it?

Python 3.11 or later, on Linux or Windows. `pip` installs Rich with it. Typer is an optional
extra, needed for the help screens, the root options and the `setup` and `doctor` commands.

## How do I install it?

If you installed a Sushi command-line tool, you already have it. To add it yourself, install it
from PyPI:

```bash
pip install sushicore
pip install "sushicore[typer]"   # with Typer
```

[Installing](../getting_started/INSTALL.md) covers working from a checkout, including a CLI you
installed with pipx, and running the tests.

## How do I use it in my own CLI?

Write a Typer application, install the `typer` extra and register the shared commands, one call
each. Build the console with `LazyConsole` so that `--help` works outside a checkout, and start
the application with `sushicore.entry.run`. [CLI integration](CLI_INTEGRATION.md) has the code,
[Command line interface](COMMAND_LINE_INTERFACE.md) lists the shared verbs and flags, and
[the help README](../../source/sushicore/help/README.md) describes the help screen.

## How does configuration work?

A CLI passes SushiCore its TOML files, by convention `cli/config.toml` and the machine-local
`cli/config.local.toml`. For appearance, the `[cli]` table, later sources win:

1. The built-in preset
2. The config files, in the order given
3. The `SUSHI_CLI_*` environment variables
4. `NO_COLOR`, which turns colour off

[Configuration](../reference/CONFIGURATION.md) lists the keys and the variables, those of the `[tool]`
table included.

## What do `setup` and `doctor` do?

`setup` installs what a module needs to build, asking before it accepts any third-party licence,
then runs `doctor`, a read-only check of the machine. Toolchains and tools go to `~/.sushisystems`, or to
the folder `SUSHISYSTEMS_HOME` names; what winget, apt or the oneAPI installer installs is system-wide. `link` and `unlink` add a module to a workspace or remove it.
Options are in [the provisioning README](../../source/sushicore/provision/README.md), and the
dependency file format is in [Dependency fragment](../reference/DEPENDENCY_FRAGMENT.md).

## Can another program read a CLI's output?

Yes, where the CLI offers machine mode. The console then writes one JSON object per line to
stdout, and a `prompt` event is answered with one line on stdin.

```json
{"event": "line", "level": "info", "message": "..."}
{"event": "result", "ok": true, "payload": {}}
```

[JSON events](../reference/JSON_EVENTS.md) gives the fields of every event.

## How is SushiCore licensed?

Apache License 2.0, commercial use included. Keep the licence and the notices with the code you
distribute. [`LICENSE`](../../LICENSE) is the binding text.

## Where do I report a problem?

Open an issue on [GitHub](https://github.com/SushiSystems/SushiCore/issues). Report a security
problem privately, as [the security policy](../../.github/SECURITY.md) describes. Check
[known issues](../backlog/README.md) first, and the [changelog](../reference/CHANGELOG.md) for
what a release changed.
