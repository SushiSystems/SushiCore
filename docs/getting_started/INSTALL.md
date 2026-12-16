# Installing

**Describes:** `pyproject.toml`

SushiCore is the Python library behind the Sushi command-line tools: `hub`, `sr`, `sa`, `sd` and
the rest. If you installed one of those, you already have it. You need this page if you're writing
a CLI on top of it, or changing it.

It needs Python 3.11 or newer.

## From PyPI

```bash
pip install sushicore            # workspace, configuration, console, cmake driver
pip install "sushicore[typer]"   # the same, plus Typer
```

Take the second one if your CLI uses Typer. The help screens, the root options and the `setup` and
`doctor` commands all need it.

## From a checkout

```bash
git clone https://github.com/SushiSystems/SushiCore
cd SushiCore
pip install -e ".[typer]"
```

pipx gives every CLI its own environment, so a CLI you installed with pipx won't see this checkout
until you put it in there:

```bash
pipx inject --editable <cli-package> /path/to/SushiCore
```

## Running the tests

```bash
pip install -e ".[test]"
python -m pytest tests -q
```

CI runs them on Ubuntu and Windows. The exact jobs are in `.github/workflows/ci.yml`.

## Running the checkers

These are the checks the Sushi repositories run on themselves. They report problems and don't try
to fix them.

```bash
python -m sushicore.tools.documentation.check_docs_layout .
python -m sushicore.tools.documentation.check_changelog .
python -m sushicore.tools.documentation.check_source_comments .
python -m sushicore.tools.layering.check_layering .
python -m pytest tests/tools
```

[The tools README](../../source/sushicore/tools/README.md) says what each one looks for.

## Releasing

Push a tag named `v*` and `.github/workflows/release.yml` publishes it to PyPI. Changing the
version in `pyproject.toml` without pushing a tag publishes nothing.
