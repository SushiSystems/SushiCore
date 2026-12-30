# Build trees and the memory gate

**Describes:** `source/sushicore/build_tree.py`, `source/sushicore/tree_reuse.py`, `source/sushicore/tree_guard.py`, `source/sushicore/build_admission.py`, `source/sushicore/build_gate.py`, `source/sushicore/edge_memory.py`, `source/sushicore/memory_need.py`, `source/sushicore/memory_reading.py`, `source/sushicore/unit_peaks.py`, `source/sushicore/tree_variants.py`, `source/sushicore/tree_name.py`, `source/sushicore/tree_catalog.py`, `source/sushicore/compiler_name.py`, `source/sushicore/former_tree_name.py`, `source/sushicore/former_tree_catalog.py`, `source/sushicore/peak_forecast.py`, `source/sushicore/build_report.py`, `source/sushicore/ninja_log.py`, `source/sushicore/build_trace.py`

Why the modules that decide which tree a build uses, and how many compiles it runs at once, are
shaped as they are. The [overview](OVERVIEW.md) says what every module of the package owns.

## `build_tree`

Every build type has a tree of its own, and Debug is the type a CLI builds unless told otherwise. Switching between Debug and Release then recompiles nothing: each tree
keeps its objects. `refuse_another_build_type` stops a configure that would give a tree a type
other than the one its cache holds, and any `-D CMAKE_BUILD_TYPE` passed beside `--type`, since
either would recompile the whole tree under the other type's flags while its name says otherwise.

A tree whose cache names a build program at a path that holds no file, a ninja that was moved or
removed, is configured again from an empty cache: `needs_configure` reports it and `configure`
deletes the cache, since CMake keeps the cached path and fails on it otherwise.

`package_build_type` gives the type of the library packages a consumer links: Release for a
Debug, MinSizeRel or sanitized consumer, which runs against the release runtime and the Release
packages beneath it, and RelWithDebInfo for its own kind.

## `tree_name`

`TreeName` holds what tells one tree from another, and its folder is `build/<compiler>-<type>` with the word of the sanitizer
and those of the features behind it, as in `build/sushisycl-debug-distributed`. The compiler is the SYCL toolchain, or in a
project that chooses none the word `compiler_name` gives its compiler, such as `clang` or `msvc`. The
[design](../design/TREE_VARIANTS/README.md) says which flags have a word.

`directory` returns a tree configured under the name an earlier release gave it, such as `build/default-debug`,
while no tree of the new name is there, because a tree compiles from empty under another path. `former_tree_name` holds the old rule.

`TreeCatalog` lists the kinds of tree a CLI makes by the options that choose them, and `select` gives those a filter of `clean` means.
`former_tree_catalog` reads the tables `register_clean_command` took before it, for a CLI that has not moved.

## `tree_reuse`

A build never removes a tree. `refuse_unreusable_tree` stops one whose generator is not the one the build uses, one that was configured for another
source folder, and one that lies at another path than the one it was configured at, because CMake can change none of the three in place;
the message names `<program> clean`, and for a tree at another path the old one. Every other difference, such as an option or a
define, is configured in place, except that a tree whose compiler launcher names a script that is gone is configured again. The tree is read through
the driver, so an in-memory tree is judged the way a real one is.

## `tree_guard`

`refuse_unfit_tree` is the call a CLI makes to judge a tree before it configures it. It runs, in
order, the refusal of another build type, of a feature set the tree's name does not claim
(`VariantClaim`, left out when the caller chose the tree's path), of a stopped memory gate, and of a
tree CMake cannot configure again, and it reads the tree through the driver. A `-D` that sets a
feature variable is not a fact about a tree, so `TreeVariants.refuse_defines` refuses it when the CLI
reads its flags. `source` is the folder CMake is configured from. A package consumer tree is
configured from its own folder, so judging it against the checkout root would refuse its own cache.

## `build_admission`

A CLI passes `launcher_defines` to its configure and compiles at the count `resolve_jobs` gives: `-j`, else the `build_jobs` key, else `default_jobs`, four under `hardware_threads`
(`CMAKE_BUILD_PARALLEL_LEVEL` when set), or `hardware_threads` for a CLI that hands it over as the default. The test command hands that count over exactly only for an explicit `-j`, and otherwise as a ceiling `choose_jobs` lowers to fit free memory.
Every compile and link of the tree then runs as `python -I build_gate.py <state> [--cache <ccache>] [--cache-device] -- <command>`. The trees of a checkout share the state folder
`build/build_gate`, so they share one memory budget and one record of unit peaks, and `refuse_a_stopped_gate` refuses a build while it holds a file named `stop`. `compiler_cache` gives
ccache from the CLI's `ccache_exe` setting or from `PATH`; `--cache-device` caches device compiles and is added only for `cache_device=True`.

## `build_gate`

The gate runs on its own, with the standard library only, and loads its siblings by path: it starts once per edge, and importing
the package would cost more than most host compiles. It admits an edge when the memory it needs is
free over a reserve of 1.5 GB. `memory_need` says what that is: each edge may still take its reserved
peak less what it holds now, the largest of these counts in full and the others at 0.6, because
compiles seldom peak together. An edge that went over its reservation is expected to reach 1.5 times
its peak so far. An edge that finds nothing running is always admitted. Edges are admitted in
arrival order. The ledger names an edge by its process id and by when that process started, which
`process_start` reads, so a new process with the number of a dead edge holds nothing and keeps no
place in the queue. A lighter edge may pass a waiting one for up to 10 s, then the queue drains, so a
heavy unit is never starved and Ninja can run at the hardware thread count without a pool sized
for the worst unit.

`edge_memory` measures an edge as it runs: through a job object on Windows, which the waiting gates
open by the running gate's process id, and through `/proc` and the children's peak resident set on
Linux. Windows does not document the job query that gives the memory held now; where it is refused,
the edge counts at its whole reservation. The peak is kept per unit and optimisation level, with the
unit's kind, in `unit_peaks.json`. A measurement the compiler ran for in full replaces the unit's
peak. A host compile may be answered by ccache, which costs almost nothing, so its measurement only
raises the peak.

`peak_forecast` gives the reservation from the closest measurement there is: the unit's own peak; 1.1
times its peak at another optimisation level; 1.5 times the peak that nine in ten units stay under in
the nearest folder above it with three measured units of its kind; or what its kind has shown. The
last one serves a link, whose folder says nothing about what it links, and a kind hardly measured: the
larger of its default and its largest peak until ten units are measured, then twice the largest peak,
within a quarter of the default and the default, and never below the largest peak. A waiting edge is
forecast again when another was measured. A file of another form holds no unit. While `stop` exists,
each waiting or new edge fails and the running ones finish, which stops a build without killing a process.
A write of the state waits up to 10 s for another program that has the file open.

With `--cache`, a host compile runs through ccache (5 GB in `build/ccache`, content compiler check)
unless the environment overrides it. A `-fsycl` compile stays uncached unless `--cache-device` is
passed for repositories that proved deterministic device objects. The gate writes to stderr.

A program that starts compilers itself goes behind the gate as a whole, and the gate admits all it
starts as one edge. `sushi_build_gate()` gives its launcher; on SushiSYCL `sushi_sycl_target()` puts it before
`sushisycl++`. No cache can read the line of such a program, so with `--cache-option <option>` the gate
hands it the cache by that option, for its host compiles alone: a source with kernels is not cached
there, with or without `--cache-device`.

When the state folder holds `time_trace.txt` (`request_time_traces` in `build_admission` writes it,
`clear_time_traces` removes it), the gate adds `-ftime-trace`, uncached, to the compile of each object
it lists by `trace_key(path)`: an absolute path, lower case, forward slashes, so trees never cross.

A host compile that succeeds has its object read for a SYCL kernel submission it instantiates,
`handler::parallel_for` or `single_task` as MSVC or Itanium mangle them. A unit compiled without a
device pass that instantiates one defines a copy with no device image behind it; the linker may keep
that copy over a device unit's, and the kernel is then missing at run time with nothing in the build
to say so. Only the symbols the object defines count, read from an ELF64 or COFF symbol table:
the debug information of a `-g` build names submissions the unit only references. An object in
another format is searched whole. The gate deletes such an object and fails the edge, naming the
symbol.

## `build_report`

`mark_ninja_log` of `ninja_log` keeps the records `.ninja_log` holds before a build. `of_build` reads
the edges the build ran from the records the log has gained since, also when Ninja rewrote the log
without its older records at the start of the run. It tells host and device compiles and links apart
from `compile_commands.json` and `build.ninja`, and joins the gate's peaks. The report gives, per kind
of edge, the count, the total and longest time and the peak memory, with the lowest free memory, the
slowest edges and the heaviest units.

## `build_trace`

`summarise_time_traces` reads every clang `<object stem>.json` that sits beside an object under a
tree and sums, over all units, the `Source` events (a header, by path), the `InstantiateClass`
and `InstantiateFunction` events (a template, by name) and each unit's `Total Frontend` and
`Total Backend`. `TraceSummary.lines()` prints the top headers and templates with the number of
units that paid for each, then the units slowest first. A header's time includes the headers it
includes, so the totals overlap by design; the ranking tells which header to trim, not what a
build would save. Traces come from `build_gate` on the units `build_admission` requests.
