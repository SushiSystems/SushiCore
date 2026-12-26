# Glossary

| Word | Meaning |
| --- | --- |
| Base fragment | `sushicore/provision/manifests/base.deps.toml`, the fragment naming what the SYCL modules share; a module asks for it with `ModuleProvision.uses_base` |
| Binary install | An unpacked release, recognised by `sushi-release.json` at its root; it gets `doctor` alone |
| Brick | A unit with one responsibility that can be detached, re-attached and rebuilt without touching its neighbours |
| Capability | What a `provides` key in a fragment names, such as `sycl-toolchain`; any one member that is present satisfies it |
| Check | One named test the doctor runs; it has a group, a `required` flag and a result of `ok`, `warn`, `fail` or `skip` |
| Checkout | A source tree of a module, recognised by its root marker |
| Closure | The fragments `setup` reads for one module: its own and, through `depends_on`, those of every module it builds on |
| Component | A frozen dataclass in `sushicore/ui` with `render(theme)`; one terminal element per file |
| Console | The facade a CLI prints through (`info`, `error`, `table` and the rest); it turns each call into a renderer call |
| Dependency root | The one folder per machine that holds installed toolchains and tools: `SUSHISYSTEMS_HOME`, else `~/.sushisystems` |
| Documentation bundle | The archive `docs bundle` writes: the published pages, their assets, the Doxygen XML and `bundle.json` |
| Doctor | The read-only report of a module's checks; exit code 1 when a required check fails |
| Event | One JSON object on one line of stdout in machine mode |
| Fragment | A `sushistack.deps.toml` file: one table per dependency a repository needs, plus the reserved `[module]` and `[sushisystems]` tables |
| Group | The job a check guards: `build`, `test`, `infer` or `eval` |
| Hardware report | One `.hwreport.json` file that holds a machine, what its devices were measured to do and every benchmark row on them; the topic `HARDWARE_REPORT` designs it |
| Help model | `HelpModel`, a help screen as data, read from a Click or Typer command by `build_model` |
| Icon set | The prefixes printed before a line, as data; a preset or a registered one |
| Legacy tree | A hub dependency tree from before the dependency root: `<workspace>/dependencies` or the folder `SUSHISTACK_DEPS_DIR` names; read, never written |
| Link pointer | The `[link] workspace` entry in a module's `cli/config.local.toml` that names the workspace the module is linked to |
| Machine mode | A console built with `JsonRenderer`; stdout carries events and nothing else |
| Marker | What marks a root by being there: the `.sushistack` folder for a workspace, the file named in a module's profile for a checkout |
| Map | What `map` shows of a repository: its module folders, files and include edges, and the page that draws them |
| Module CLI | The CLI of one module: `sr`, `se`, `sa`, `sb`, `sd` or `st`; `hub` is the workspace's CLI |
| Profile | `ModuleProfile`, what one CLI says about itself: name, command, environment prefix, root marker |
| Publish list | `docs/publish.toml`, where a repository says which sections of its manual it publishes |
| Registry | `registry.toml` in the dependency root, the record of what is installed and which modules use it |
| Renderer | An object with the eight drawing methods `Console` calls; `RichRenderer`, `PlainRenderer` and `JsonRenderer` ship |
| Selection | `ToolchainSelection`, which toolchain components one `setup` run installs, derived from the fragments and what is on the machine |
| Sink | `ConfigSink`, where the configure step writes its result: a workspace's `[tool]` table or a module's `cli/config.local.toml` |
| Stamp | `.sushi_toolchain.json`, the file inside an installed toolchain that says what it is |
| Theme | The style tokens of the console, as data; a preset or a registered one |
| Work folder | `docs/agent/<YYYY_MM_DD>_<WORK_NAME>/`, the files of a piece of work opened before the folder closed to new work |
| Workspace | A folder holding `.sushistack/workspace.toml`, which records the modules linked to it and the tools they share |

## Design topics

A topic is a module or a subject that spans modules, and it has one design document.
The list is generated in `docs/design/README.md`.

**BACKLOG**: The backlog commands read and change the entries; `close` takes no commit, and a store that holds merge conflict markers is one fault. See [the design](../design/BACKLOG/README.md).

**COMMIT_GATE**: A hook that judged the whole tree refused every commit for any old finding; the topic leaves only the commit-msg hook at commit and runs every checker through `check` and CI. See [the design](../design/COMMIT_GATE/README.md).

**DEVICE_SELECTION**: A person gives each device of a machine one level, `off`, `build`, `use` or `share`, and setup, the build, a program and work sharing all follow it. The list, the levels and the command are in sushicore; no CLI has the command yet, and setup, the build and the runtime do not ask it. See [the design](../design/DEVICE_SELECTION/README.md).

**GPU_TOOLKIT_SELECTION**: The estate pinned CUDA 12.6.3 on every machine, for one reason: CUDA 13 dropped Pascal (sm_6x), and the owner develops on a Pascal card, so a newer toolkit broke that build at the ptxas... See [the design](../design/GPU_TOOLKIT_SELECTION/README.md).

**MAP**: A person asks who depends on whom in a CMake repository; the topic draws the dependencies as one graph and answers in the terminal. See [the design](../design/MAP/README.md).

**RELEASE_TRAIN**: A one-line SushiCore fix took a release of every Sushi library in dependency order; the topic removes the upper bound, the copied checkers and the hand walk that caused it. See [the design](../design/RELEASE_TRAIN/README.md).

**STANDALONE_PROVISIONING**: A person who clones one open-source Sushi module must be able to build it after one command, without installing hub. See [the design](../design/STANDALONE_PROVISIONING/README.md).

**TREE_VARIANTS**: A flag such as `--distributed` changes what a build tree contains and still builds in `default-<type>`, so it destroys the plain build; the topic gives each enabled feature a tree of its own. See [the design](../design/TREE_VARIANTS/README.md).

**UNLINKED_CHECKER**: The checker that reports unlinked files, docs pages, C++ headers and unused module-private Python definitions in one pass, without a build, and only what it proves unreferenced. See [the design](../design/UNLINKED_CHECKER/README.md).

**BUILD_THROUGHPUT**: The topic gives every Sushi C++ repository the same CMake policy modules, admits compiles by free memory, caches them with ccache and keeps the timestamps of unchanged package headers. See [the design](../design/BUILD_THROUGHPUT/README.md).

**BUILD_PURPOSE**: What a build makes stays on this machine or is given away; the command knows which, `--runs-on` overrides it, and `package` makes a library while `ship` makes a program. See [the design](../design/BUILD_PURPOSE/README.md).

**SYCL_TOOLCHAINS**: A module's CLI chooses one of the four SYCL toolchains; the choice names the build tree, enters the key of each package that compiles SYCL and reaches the libraries the build makes. See [the design](../design/SYCL_TOOLCHAINS/README.md).
