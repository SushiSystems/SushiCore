# map

Reads who depends on whom in a CMake or Python repository, looks for what is wrong with it, and shows
both: as a map in a window for a person, or as text and JSON in the terminal for a person or an agent.
It needs no configured build tree and runs no CMake; it reads the `CMakeLists.txt` files, the
`#include` and `import` lines of the working tree, and the git history.

## Commands

A Sushi command line mounts the group as `map`. In a repository without one,
`python -m sushicore.map` does the same from the repository root.

| Command | Answer |
| --- | --- |
| `se map` | Writes `build/map/index.html` and opens it in an app window of Chrome, Edge or Chromium, or in the default browser when none of them is installed. |
| `se map problems` | Everything the rules below find, each with the line that shows it, the reason it matters and what to do. |
| `se map brief core` | What to know before changing `core`: its tier, its page, its users, its needs, the files others include and its findings. |
| `se map who core` | Which modules depend on `core`, with the first include of each, or the CMake line of one that includes nothing. |
| `se map deps frame` | Which modules `frame` depends on. |
| `se map why editor astro` | A shortest chain from `editor` to `astro`, with the line that makes each step. |
| `se map detach audio` | What still needs `audio` if it were unplugged: modules, includes, files, CMake lines. |

A module is named by its name or by its folder.

| Option | On | Does |
| --- | --- | --- |
| `--json` | `problems`, `brief` | Prints one JSON document, for an agent or a script. |
| `--rule NAME` | `problems` | Runs this rule only. May be given more than once. |
| `--all` | `problems` | Prints every finding and every line of it, where the plain output stops at a few. |
| `--check` | `problems` | Exits with status 1 when there is a violation the repository has not accepted. Waste and advice never fail it. |

`problems core` keeps only the findings that name `core`.

## The rules

A **violation** breaks the structure the repository declares. **Waste** is something kept that nothing
needs. **Advice** names a place where the structure holds and could be better.

| Rule | Severity | Finds |
| --- | --- | --- |
| `module-cycle` | violation, in `check` | Modules that include each other in a circle. A module and one inside its folder make no circle, and neither does a folder of several targets. |
| `upward-dependency` | violation | A lower tier that includes or links a higher one, by the tiers `K_TIER_ORDER` and `K_DOMAIN_TIERS` declare in `tools/settings.py`. |
| `private-reach` | violation, in `check` | An include of a header another module keeps below `source`, `src`, `detail` or `internal`, outside its `include` folder. A module without an `include` folder keeps nothing private, and one that links the internal target may read it. |
| `header-cycle` | violation, in `check` | Files that include each other in a circle, inside one module too. An include below its file's own code closes no circle, since that code is read first whichever file comes first. |
| `undeclared-dependency` | violation | An include no CMake line declares. A module that links a library with neither code nor a readable link is left out. |
| `unused-dependency` | violation | A dependency CMake declares that nothing includes. |
| `unused-module` | waste | A library no shipped code uses. One the root target links, or the tests of another module use, is left out. |
| `test-only-header` | waste | A header that only its own source and its own tests include. |
| `cheap-cut` | advice | One include whose removal frees its module of five or more others; the fifteen largest. |
| `hub-module` | advice | A module many use that itself uses many. |
| `busy-base` | advice | A module eight or more use that ten or more recent commits changed, and that is in the top tenth of the modules by both counts. |
| `hidden-coupling` | advice | Two modules that eight or more commits changed together, at least 40% of the quieter one's, with no dependency between them. A commit that touches more than ten modules is not counted. |

The two rules at the end read the last 2000 commits and find nothing where there is no git history. Vendored code
and test programs are left out of every rule. A finding is a reason to look, not a verdict: an unused
library may be there for another repository.

## In the shared check

`python -m sushicore.tools check .` runs the three rules marked `in check` in every repository, as
`layering/check_module_graph.py`. The source lines alone prove what they find. The checker reads only
the includes every build reads: one under a condition other than the include guard, one in a comment
and one that a second file could answer are left out, so it can report less than `map problems`. The
other violations rest on a static reading of CMake and are judged by `map problems --check` alone.
A private header reached by a relative path below `modules/<tier>/` is reported by `check_layering.py`
and not a second time.

## Accepted findings

A finding the owner keeps on purpose is written in `accepted_findings.toml` in the `tools/` folder of its repository, with its reason. It
then fails no check and carries no mark on the map; `map problems` and the window list it apart.

```toml
format_version = 1

[[accepted]]
rule = "module-cycle"
names = ["modules/graph", "modules/runtime"]
reason = "The two are released together, and the split is planned."
```

| Key | Holds |
| --- | --- |
| `rule` | The name of any rule of the table above |
| `names` | What the finding is about, in any order: the module folders, or the files for `header-cycle` |
| `reason` | Why it stays; an entry without one is refused |

`names` has to match the finding exactly, so a circle that grows by one module is reported again. An
entry no finding matches any more is listed by `map problems`, and the shared check fails on it when
its rule is one of the three. `names` of each finding is in the output of `--json`, and **Copy an
accepting entry** in the window copies the whole entry with an empty reason.

| `format_version` | What the reader does |
| --- | --- |
| 1 | Reads it |
| none, or any other | Refuses the file and names both versions |

## The window

The map places a module by what it uses: **a module uses what is below it**. The declared tiers are
stacked highest first, and inside a folder a user stands before what it uses. No line is drawn at
rest. The lighter a box, the more modules rest on it. A mark in its corner says a rule names it: a red
triangle for a violation, a yellow ring for waste, a violet diamond for advice.

| View | Answers |
| --- | --- |
| **Map** | Where things are. Zooming in opens a module into its folders and files. |
| **Matrix** | Every dependency between shipped modules at once: a row depends on its column. In a layered repository the marks stay on one side of the diagonal. |

The **Focus** button opens over either view. It shows who uses the selected module or file on the
left and what it depends on at the right, joined by arrows whose width follows the include counts.
Clicking a neighbour moves to it, and pressing the button again returns to the view below. The arrows
are measured from the boxes, so they fit every window; in one narrower than 1000 pixels the list of
findings makes room for them.

The tests stand on the map beside the other modules, in their own folder. They add nothing to how
light a module is drawn. In a repository of several hundred modules a box holds the name on one line.

The list on the left holds the rules with their counts. Opening a rule lights the modules it names,
draws the lines between them and dims the rest; choosing one finding flies to it and explains it in
the panel, where **Copy for an agent** copies its place, reason and remedy as text. The accepted
findings are at the end of the list with their reasons.

| Action | Result |
| --- | --- |
| Scroll, drag | Zooms and pans. |
| Hover or click | Tints what it depends on blue and who uses it orange. A click also opens the panel with its page, dependencies, users and findings. |
| Double-click, **Zoom in** | Flies into the box. |
| **Focus**, in the header or the panel | Opens the focus on the selection, or on the finding that is lit; again closes it. |
| **Unplug**, in the panel | Takes the selection out and marks what still needs it. |
| **Whole map** | Shows everything again. |
| The trail at the top, the arrow, Backspace | Goes to an outer folder, or back to the last place. |
| `/` | Starts a search. |
| `1`, `2`, `F`, `W` | Opens the map, the matrix, the focus, the whole map. |
| Escape | Steps out once: of the focus, of the matrix, then a folder at a time. |

The page is one HTML file with no network access and no library.

A folder whose included code no module owns counts as a module on the page.

## What counts as a module

A folder whose `CMakeLists.txt` declares a target, with `add_library`, `add_executable` or a
`<prefix>_add_<kind>(NAME ...)` wrapper. In a repository whose CMake files declare nothing but tests, a
folder with an `__init__.py` is a module too, and an `import` counts as an include. A file belongs to the nearest module folder above it. The root
`CMakeLists.txt` owns no files, and a link to one of its targets counts as a link to what that target links.

## What counts as declared

| CMake | Declares |
| --- | --- |
| `target_link_libraries`, a `<prefix>_link` wrapper or a wrapper's dependency list | A dependency on the module named. A link on a target that no line declares, such as one a wrapper made, belongs to the folder it is written in. |
| `$<COMPILE_ONLY:t>`, a `COMPILE_ONLY_DEPENDS` list, `$<TARGET_PROPERTY:t,INTERFACE_INCLUDE_DIRECTORIES>` | A dependency taken for headers. It is used when a chain of includes reaches the module, directly or through another header. |
| A link to an `INTERFACE` target that hands on other modules' include folders, written plainly or inside `$<BUILD_INTERFACE:...>` | Those modules, and what that target links. |
| A link to the target `<prefix>_add_module_internals(m)` creates | `m` and everything `m` links, its private dependencies included. |
| A link to a module that publicly links `Pkg::Name` | That the module's files may include `<Pkg/...>`. A file that does uses the link. |

An include folder a target adds for itself by path declares nothing.

## Limits

The reading is static. No condition is evaluated, so a target or a link inside an `if()` counts as
present, and a variable holds what every branch of it sets. No other generator expression is read, and neither is what a function body declares. An
`#include` inside a raw string literal is text. An include that two files could answer at the same
distance is left out. A dependency on a target that owns no header, a dependency of a folder that
owns no code, and a dependency a target only brings along are never listed as unused.

A Python import is read when it starts its line, so one inside a function or an `if TYPE_CHECKING:` is
left out, and so is one built at run time. TypeScript and Rust imports are not read.

## Extending

A new rule is a class with a `card` and a `find`, as `FindingRule` in `finding.py` says, in its own file
under `rules/`, named in `K_RULES` of `problem_finder.py`. The commands and the page read the rest from
its card; `is_gate` on the card puts it in the shared check, and is for a rule the source lines alone
prove. A new language implements `SourceLanguage` in `source_language.py` and is named in
`K_LANGUAGES` of `languages.py`. A new command implements `MapCommand` in `map_command.py`, in its own
file under `subcommands/`, and is named in `K_COMMANDS` of `commands.py`. Another source of files implements `RepositoryFiles` in `repository_files.py`, another history
`ChangeHistory` in `change_history.py`, and another way of showing the page `Window` in
`sushicore/app_window.py`. All three are arguments of `create_map_app`, so none needs a change to the commands. A new view is a
class with `rebuild`, `render` and `reveal`, named in `VIEWS` of `assets/screen.js`. A new script of the page goes in `assets/` and is named in
`K_SCRIPTS` of `map_page.py`, after the ones it uses; its rules are tested in `tests/map/test_map_page/`.
