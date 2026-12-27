# hardware_report

Measures what the devices of a machine can do and how a project's benchmarks run on them, writes
that as one file, and compares the files of many machines. It knows no device and no project: a
command line names its benchmarks, and a benchmark names its device.

**Depends on:** `sushicore.errors`, `sushicore.error_mode_api`, and `sushicore.app_window`, which opens
the page.

## Commands

A Sushi command line mounts the group as `report` with `register_report_command`. In a repository
without one, `python -m sushicore.hardware_report` reads report files; it has no benchmarks to run.

| Command | Does |
| --- | --- |
| `collect` | Runs every benchmark on every device and writes one `.hwreport.json`. `--only` and `--device` narrow it, `--label` names the machine, `--timeout` bounds one program, and `--silence` stops one that writes no new result. |
| `kit` | Packs the built benchmarks, their libraries and the collector into a zip. The person who gets it unpacks it and runs `python collect.py`; Python 3.11 and a graphics driver are all it needs. |
| `show` | Prints the devices, their ceilings and the findings of any number of reports. |
| `page` | Draws the reports side by side as one HTML page that needs no network. |
| `export` | Writes the reports as CSV tables. |

`show`, `page` and `export` take report files or folders of them, and read the folder `collect`
writes to when none is named.

## What a command line states

A `SuiteSource` gives the suite built in a tree, the libraries the programs load by name while they
run, the licence files of a kit, and the folder for results. The programs write the
[result stream](../../../docs/reference/HARDWARE_REPORT.md) when `SUSHI_BENCH_RESULTS` names a file.
One of them, the device program, lists the devices and measures their properties.

## Parts

| Folder | Holds |
| --- | --- |
| `record/` | The report as plain data, the reader of the result stream, and the reader and writer of the report |
| `collect/` | The machine probe, the process launcher, the redactor and the collector. Standard library only, since a kit carries it. |
| `analyse/` | The ceilings, the judged rows, the rules, and the three outputs: terminal, page, tables |
| `kit/` | The shared libraries a program needs, read from its import table or `ldd`, and the archive |

`check_package_layers` holds the order of these modules.

## How a row is judged

A row states the operations and the bytes of one iteration. The device was measured for both, so a
perfect kernel would need

```
max(operations / compute rate, bytes moved / bandwidth of that working set)
```

seconds. That time over the measured time is the row's *share of the ceiling*, and the larger term
names its *limit*: `compute`, `matrix unit` or `memory`, or `launch` when starting its kernels takes
longer than either. A row that states no cost has a rate and no share.

| Ceiling | Taken from |
| --- | --- |
| Compute rate | The best rate of the row's element type and the wider ones, since a kernel may compute in one of those |
| Compute rate on matrix units | `matrix_compute`; where it was not measured, the row has no share |
| Bandwidth | The best copy or read measured over at least the larger of the bytes read and the bytes written: a kernel that writes where it read touches no more |

An operation is what the benchmark counts as one. A row of `exp` that counts one operation per
element does the work of many, so its share says how it compares across devices and sizes, and not
how much faster it could be.

A kernel is named by its program, its operation and its element type, because two programs may time
operations of one name. The share is of the device's own ceiling, so a laptop and a workstation can be compared: a kernel at
70 % on one maker's devices and at 20 % on another's has a problem on the second.

## The rules

| Rule | Finds |
| --- | --- |
| dead program | A program that crashed, failed or ran out of time, with the row it was at |
| unmeasured adapter | A graphics card of the machine that the benchmarks saw no device for |
| below ceiling | A kernel under 40 % of its ceiling, at its worst size |
| behind peers | A kernel at less than half the share it reaches on another device |
| size cliff | A rate under 60 % of the best one at a smaller size |
| many launches | An operation whose kernel starts take half its time |
| host overhead | An operation whose device waits for the host half the time at its largest size |
| unstable timing | A program with a row whose quartiles are more than 15 % apart |
| drift | A device that kept less than 90 % of its first rate until the end |
| above ceiling | A row 25 % faster than the device was measured to allow, so its share is wrong |
| battery power | A machine that ran on its battery |
| lost measurement | What the collection could not measure, and a second entry of one device |
| slow device | Rows left out of every comparison, because the device ran below its best speed in them or in their whole program |
| fault at exit | Programs that wrote every row and failed while they closed; their rows count |

A rule is a class with `find(fleet)` in `analyse/rules/`, listed in `analyse/diagnosis.py`; each
`Finding` it yields holds the rule's name. A new one adds a file and a line there.

## Limits

- Two devices of one name in a machine are measured once; the report names the one left out.
- A program that never states which row it runs is reported dead after its last finished row.
- The page has eight device colours; every device after the eighth is grey. The device buttons hide
  the ones that are not of interest.
- A kit runs on the operating system and processor architecture it was packed on.
