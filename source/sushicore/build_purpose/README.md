# sushicore.build_purpose

What a build is made for: the machine that runs it, or any machine. A CLI whose project differs between
the two declares a switch, and gets the option `--runs-on` and a second tree. Why it is shaped so is in
[the design](../../../docs/design/BUILD_PURPOSE/README.md), and how a CLI uses it in
[CLI integration](../../../docs/guides/CLI_INTEGRATION.md#what-a-build-is-made-for).

## What it owns

| Name | File | Does |
| --- | --- | --- |
| `Purpose` | `purpose.py` | The two values, `this-machine` and `any-machine` |
| `default_purpose`, `choose_purpose` | `purpose_rule.py` | What a command builds for: the command itself, then the settings with the environment over them, then the option |
| `K_RUNS_ON_FIELD`, `K_RUNS_ON_VARIABLE` | `purpose_rule.py` | The config key `runs_on` and the variable `SUSHI_RUNS_ON` |
| `PurposeSwitch` | `purpose_switch.py` | The CMake variable a project reads, the word of its tree and the arguments of the library packages below it |
| `runs_on_option` | `runs_on_option.py` | The default of the `--runs-on` parameter of a command |

It depends on `sushicore.tree_variants` for the name of a tree and on `sushicore.errors`. Typer is
imported when an option is made.
