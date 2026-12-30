# SushiCore

**Describes:** `pyproject.toml`, `source/sushicore/entry.py`

The shared library under the Sushi developer CLIs (`hub`, `sr`, `se`, `sa`, `sb`, `sd`, `st`, `sy`):
workspace lookup, layered TOML configuration, terminal and JSON output, help screens, the cmake
and ctest driver, and the `setup` and `doctor` provisioning every module CLI registers.

```python
import typer

from sushicore.entry import run

app = typer.Typer(name="sx", no_args_is_help=True)


@app.command("build")
def build() -> None:
    """Configure and build."""


run(app, report=print)
```

Source: not compiled

`run` turns any error sushicore raises into one line and exit code 1.

## Build

```bash
pip install -e ".[test]"
python -m pytest
```

The tests of the dependency map's page and the hardware report's page also need Node.js 24 on `PATH`.

## Status

Used by the CLIs of all ten Sushi repositories that have one. Planned work is in
[`docs/backlog/README.md`](docs/backlog/README.md).

## Documentation

The manual starts at [`docs/README.md`](docs/README.md); installing a checkout in place of the
PyPI package is in [`docs/getting_started/INSTALL.md`](docs/getting_started/INSTALL.md).
Contributions from outside Sushi Systems are not accepted yet; [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md)
says how a change lands.

## Licence

Open source under the Apache License 2.0; see `LICENSE`. Third-party software is listed in
`NOTICE.md`. Every earlier version is under the Apache License 2.0 as well; see `NOTICE.md`.
