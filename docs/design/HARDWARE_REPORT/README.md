# Hardware report

**Status:** Open — phases 2, 3 to be verified
**About:** One file per machine that says what its devices can do and how every kernel ran on them, and the views that compare many of them
**Modules:** `source/sushicore/hardware_report`

## Problem

A kernel tuned on one graphics card is slow on another, and its author does not own the other card.
The people who do own it can run the benchmarks, but the printed table they send back is not enough
to work from: it says how fast a row was and not how fast that device could have been, it leaves out
the driver, the memory and the caches, and a benchmark that crashed leaves nothing at all.

## Solution

One command measures the machine and writes one file; another reads any number of those files. The
file holds raw samples and stated facts, and no judgement, so a rule that is written next year judges
a file that was sent today.

Each device is measured before it is judged. A row's result is then a share of what that device was
shown to do, which makes a laptop's integrated graphics and a workstation card comparable, and a
kernel that is far from the ceiling on one maker's devices alone is the one to work on.

The package names no maker, no model and no project. A device states its own facts, the project
states its own benchmarks, and a rule compares numbers.

## Literature review

- Williams, Waterman and Patterson, "Roofline: an insightful visual performance model for multicore
  architectures", 2009. A kernel is bound by the compute rate or by the memory bandwidth, and its
  operations per byte say which. The judging rule is this model written as a time.
- Pennycook, Sewall and Lee, "A metric for performance portability", 2016
  ([arXiv:1611.07409](https://arxiv.org/abs/1611.07409)). Efficiency is taken per platform and
  compared across platforms. The rule `behind peers` compares such efficiencies.
- MT4G, 2025 ([arXiv:2511.05958](https://arxiv.org/abs/2511.05958)), finds the caches of NVIDIA and
  AMD devices with microbenchmarks. It is a program for CUDA and HIP; the measurements here are left
  to the project's own device program, which runs wherever the project's kernels run.
- Mei and Chu, "Dissecting GPU memory hierarchy through microbenchmarking", 2015
  ([arXiv:1509.02308](https://arxiv.org/abs/1509.02308)), reads cache sizes from the latency of a
  chain of dependent loads. The property `access_latency` is that chain over a growing working set.
- `llama-bench` of llama.cpp prints one line per run with the device, the build and the samples, which
  is why tables made by its users can be joined. A crash there still ends the whole run.

## Design

```mermaid
flowchart LR
    program[benchmark program] -- result stream --> collector
    device[device program] -- devices, properties --> collector
    probe[machine probe] --> collector
    collector --> file[(report file)]
    file --> ceilings --> rows[judged rows] --> rules
    rows --> page
    rules --> page
    rules --> terminal
    rows --> tables
```

**A process per program and device.** A driver fault kills one program and not the collection. The
program appends to its stream line by line, so the rows before the fault are kept and the row at the
fault has a name where the program states it. The report file is written anew after each program.

**The device is chosen from outside.** A program measures the first device it sees. The collector sets
the variables the device program gave for a device, so no benchmark needs a device option.

**A ceiling is measured the way kernels use the device.** Memory moves faster out of a cache, so the
read and the copy rate are curves over the working set, and a row is held against the rate at its own
size. A type that a kernel may widen, such as `HALF` computed as `FLOAT32`, has the best rate of the two
as its ceiling. Matrix units compute a product several times faster than the ordinary ones do, and no
other kernel reaches them. They have a ceiling of their own, and a row says whether it used them.

**A kernel is an operation of a program.** Two programs may use one operation name for different work,
so a rule compares rows of one program, operation and element type.

**The device program measures twice.** Once before the suite, for the ceilings, and a shorter time
after it. A device that is slower at the end was hot or shared, and its rows are read with that in
mind.

**A slowed device is not a slow kernel.** A graphics card lowers its clocks when a program gives it
little to do, and another program can take a share of it. The program says for each row whether the
device was at full speed, and at its end the best rate its device reached on one fixed load
(`product_rate`). The analysis leaves out of every comparison a row that was not, and a program whose rate
is under 75 % of the best one of that device. The rule `slow device` names them, because a row that is
silently missing reads like a kernel nobody measured. A card that is shared through every program alike
is not seen.

**Silence ends a program.** A kernel that takes minutes for one row would hold the collection until the
time limit. A program that writes no new result for `--silence` seconds is stopped and recorded with the
row it was at.

**The collector asks for nothing private.** The probe asks for no serial number and no name, and the
redactor cuts the user's name, the computer's name and the home folder out of errors, problems,
printed lines, skip reasons and device facts. The sender can read the file, which is why it is text.

**The kit carries the collector as source.** `record/` and `collect/` use the standard library alone,
so the person who runs the benchmarks installs Python and no package. The libraries of the programs
come from their import tables and not from a list, because a list goes stale.

**The page is one file.** Data, style and scripts are inside it, and it asks the network for nothing.

The formats are in [Hardware report files](../../reference/HARDWARE_REPORT.md), and the parts and the
rules in the [module's README](../../../source/sushicore/hardware_report/README.md).

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | Formats, collector and machine probe | verified |
| 2 | Ceilings, rules, terminal view, tables and page | built |
| 3 | Kit for a machine without a checkout | built |

## Open questions

None.
