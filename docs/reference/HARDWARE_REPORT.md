# Hardware report files

**Describes:** `source/sushicore/hardware_report`

Three files carry the measurements of a machine. A benchmark program writes a *result stream* while
it runs. The collector puts the streams of every program on every device into one *report*, the file
a person sends. A *suite file* tells the collector of a kit which programs to run. The code is
[`sushicore.hardware_report`](../../source/sushicore/hardware_report/README.md).

A reader refuses a member it does not know and a required one that is missing. It reads version 1 and
version 2 of the stream and of the report and refuses any other version with a sentence that names it. Eight members may be null or left out, which means
that nothing is known: `cost` of a row, `dtype` and `size` of a property, `exit_code` and `unfinished`
of a program, `on_battery` of the machine, and `matrix_unit` and `full_speed` of a row.

## The result stream

A program writes the stream to the path in the environment variable `SUSHI_BENCH_RESULTS`, and
writes nothing when the variable is not set. The file is UTF-8, one JSON object to a line, and each
line is flushed when it is written, so a program that dies leaves every row it had finished. A last
line cut in the middle is passed over.

| `kind` | Members | Written |
| --- | --- | --- |
| `stream` | `format` `"sushi.bench_results"`, `format_version` `2`, `program`, `project`, `project_version`, `build` | First |
| `device` | `index`, `name`, `selection`, `facts` | Once per device the program ran on or lists |
| `begin` | `operation`, `dtype`, `size` | Before a row, so that a crash has a name |
| `measurement` | The members of a row, below | After a row |
| `skip` | `operation`, `dtype`, `reason` | For a row the device cannot run |
| `characteristic` | The members of a property, below | By the device program, and `product_rate` by any |
| `error` | `message` | When the program gives up |
| `end` | none | Last; a stream without it was cut |

`selection` maps environment variables to the values that make a process see this device alone.
`facts` maps names to a number, a text, a flag or a list of them. Two facts have a meaning to the
rules: `vendor_id`, the PCI vendor as a number, and `is_cpu`.

### A row

| Member | Holds |
| --- | --- |
| `operation`, `dtype`, `size` | The name of the row; `size` is a whole number |
| `wall_s` | The seconds of each timed iteration on the host clock, recording and run together |
| `device_s` | The span of the kernels of each iteration on the device clock; empty without one |
| `work`, `rate_unit`, `rate_scale` | The row's rate is `work / rate_scale / seconds` in `rate_unit` |
| `cost` | `operations`, `read_bytes` and `written_bytes` of one iteration, or null |
| `dispatches` | Dispatches of one iteration; a dispatch that submits several kernels counts once |
| `kernels` | The names of the kernels that ran |
| `variants` | The implementation chosen for each product, where there is more than one |
| `matrix_unit` | Whether a kernel computed on the device's matrix units; a row without the member used none |
| `full_speed` | Whether the device ran at its best speed before and after the row; without the member nobody looked. The analysis compares no row where it did not |

The element types are `HALF`, `FLOAT32`, `FLOAT64`, `COMPLEX32` and `COMPLEX64`; a complex type is
judged by the compute rate of its real type.

### A property

`name`, `unit`, `value`, `dtype` or null, `size` in bytes or null, and `samples`, the value of each
repetition. The `size` of `product_rate` is the order of its matrices.

| `name` | Unit | Measured at |
| --- | --- | --- |
| `compute` | operations per second | Each real element type |
| `matrix_compute` | operations per second on the matrix units | The element type they multiply |
| `copy_bandwidth` | bytes per second, read and written together | One size larger than every cache, or a working set of each size, both buffers counted |
| `read_bandwidth` | bytes per second | A working set of each size |
| `access_latency` | seconds per dependent load | A working set of each size |
| `launch` | seconds on the device clock | An empty kernel |
| `round_trip` | seconds on the host clock | An empty kernel, submitted and waited for |
| `upload`, `download` | bytes per second | A copy between the host and the device |
| `product_rate` | operations per second | FLOAT32 matrix products, the best of a program; every program may write it |

## The report

`<label or device>-<date>.hwreport.json`: one JSON object with `format` `"sushi.hardware_report"`
and `format_version` `2`.

| Member | Holds |
| --- | --- |
| `created`, `label` | The time in UTC, and the name the person gave the machine |
| `suite` | `project`, `version` and `revision` of the benchmarks |
| `machine` | `system`, `system_version`, `processor`, `memory_bytes`, `memory_mhz`, `memory_modules`, `adapters`, `on_battery` |
| `devices` | Per device: `device`, the properties `before` and `after` the suite, and `programs` |
| `unselected` | The devices the programs can use and the person left out, each with its name and facts |
| `problems` | What the collection left out and why |

A program holds `program`, `end` (`finished`, `fault_at_exit`, `failed`, `crashed`, `timed_out` or `not_started`),
`seconds`, `exit_code`, `exit_meaning`, `measurements`, `skips`, `errors`, `unfinished`, the row that
was running when it died, `last_lines`, what it printed last if it did not finish, and `characteristics`, the properties it
wrote. The analysis leaves a program out whose `product_rate` is under 75 % of the best one that a program reached on the
same device with matrices of the same order. `fault_at_exit` is a program that
wrote its `end` line and then died or hung, so none of its rows is missing.

The machine probe asks for no computer name, user name or serial number. The collector cuts the
user's name, the computer's name, the home folder and the suite's folder out of the errors, the
problems, the last printed lines, the reasons of skipped rows and the facts of a device. The label a
person gives with `--label` is kept as typed. Names a program writes, such as those of devices,
operations, element types, kernels and properties, are kept as written.

## The suite file

`suite.json` at the top of a kit: `format` `"sushi.bench_suite"`, `format_version` `1`, `project`,
`version`, `revision`, `programs` (`name`, `path`, `arguments`), `library_folder`, and
`device_program` with `path`, `list_arguments`, `before_arguments` and `after_arguments`. Paths are
below the kit's folder. The collector puts `library_folder` first where the system looks for libraries, and
on Linux marks the programs as executable, which not every tool that unpacks a zip does.

## Versions

| Format | Version | A reader |
| --- | --- | --- |
| `sushi.bench_results` | 1 | reads; no `full_speed` |
| `sushi.bench_results` | 2 | reads |
| `sushi.hardware_report` | 1 | upgrades: no `full_speed`, no `characteristics` of a program, and no `unselected`, so a card the person left out counts as one the programs did not see |
| `sushi.hardware_report` | 2 | reads |
| `sushi.bench_suite` | 1 | reads |
| any of them | another | refuses, naming both versions |

## The tables

`report export` writes four CSV files with a header line, one record per line:
`measurements.csv` holds a row of a benchmark with its judgement, `characteristics.csv` a property,
`devices.csv` one fact of a device, and `findings.csv` what the rules found.
