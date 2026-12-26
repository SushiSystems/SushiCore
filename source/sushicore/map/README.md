# map

Reads who depends on whom in a CMake repository and shows it: as a graph in a window, or as an answer
in the terminal. It needs no configured build tree and runs no CMake; it reads the `CMakeLists.txt`
files and the `#include` lines of the working tree.

## Commands

A Sushi command line mounts the group as `map`. In a repository without one,
`python -m sushicore.map` does the same from the repository root.

| Command | Answer |
| --- | --- |
| `se map` | Writes `build/map/index.html` and opens it in an app window of Chrome, Edge or Chromium, or in the default browser when none of them is installed. |
| `se map who core` | Which modules depend on `core`, with the first include of each, or the CMake line of one that includes nothing. |
| `se map deps frame` | Which modules `frame` depends on. |
| `se map why editor astro` | A shortest chain from `editor` to `astro`, with the line that makes each step. |
| `se map detach audio` | What still needs `audio` if it were unplugged: modules, includes, files, CMake lines. |
| `se map problems` | Include cycles, includes no CMake line declares, and declared dependencies nothing includes. Test programs are left out: a project's test macro links for them. With `--check` the command exits with status 1 when any of the three lists has a line. |

A module is named by its name or by its folder.

## The window

The page draws the repository as one tree of dots: folders, modules and files. Farthest out it shows
the top folders. Zooming in opens a folder into what it holds, a module into its folders and a folder
into its files, each inside a faint circle that carries its name. A folder that holds only one folder
is drawn as one dot under the outer name, or as `outer/inner` when the inner one is a module.

A thin line is a dependency between the closed dots that hold its two ends, so the same include is a
line between two folders from far away and between two files up close. A dashed line is a dependency
CMake declares that nothing includes. In a graph of up to 1500 dots a line is hidden when a longer
path already connects its ends.

| Action | Result |
| --- | --- |
| Scroll | Zooms; folders and modules open and close with it. |
| **Zoom**, **Overview**, **Modules**, **Files** | Lets the zoom choose the depth, or holds it at the top folders, the modules or every file. |
| Drag the background or an open circle | Pans. |
| Drag a dot | Moves it inside its folder. The move is kept between runs. |
| Hover or click | Lights what it depends on in blue and who uses it in orange. A click also opens the panel. |
| Double-click, **Zoom in** | Flies to the dot and opens it. On the empty canvas it shows the whole map. |
| **Tests** | Adds the test modules, which are off at the start. |
| **Arrows** | Puts an arrow head on every line. |
| **All links** | Shows the lines a longer path hides. |
| **Problems** | Lists the cycles and the undeclared and unused dependencies in the panel. |
| **Unplug**, in the panel | Takes the selection out and marks what still needs it. |
| **Fit**, **Reset** | Shows the whole map again; forgets the moved places. |

The search box finds a module, folder or file by name or path and flies to it. The panel shows the
selection's `README.md` and pages, its dependencies, its users and the repository's problems. Escape
closes the panel and then shows the whole map, `/` starts a search and `F` fits the map. The page is
one HTML file with no network access and no library.

A folder whose included code no module owns counts as a module. In a repository that declares no
CMake target but its tests, every folder that holds a file counts as one.

## What counts as a module

A folder whose `CMakeLists.txt` declares a target, with `add_library`, `add_executable` or a
`<prefix>_add_<kind>(NAME ...)` wrapper. A file belongs to the nearest module folder above it. The root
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

## Extending

Another source of files implements `RepositoryFiles` in `repository_files.py`; another way of showing
the page implements `Window` in `sushicore/app_window.py`. Both are arguments of `create_map_app`, so neither
needs a change to the commands. A new script of the page goes in `assets/` and is named in
`K_SCRIPTS` of `map_page.py`, after the ones it uses; its rules are tested in `tests/map/test_map_page/`.
