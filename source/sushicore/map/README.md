# map

Reads who depends on whom in a CMake repository and shows it: as a zoomable window, or as an answer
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
| `se map problems` | Include cycles, includes no CMake line declares, and declared dependencies nothing includes. Test programs are left out: a project's test macro links for them. |

A module is named by its name or by its folder.

## The window

| Action | Result |
| --- | --- |
| Scroll | Zooms. Folders open into modules, and modules into their folders and files, as they grow. |
| Drag the background | Pans. |
| Drag a closed folder or module, or the header of an open one | Moves the box. The arrangement is kept between runs. A file does not move; dragging it pans. |
| Click | Selects. Blue arrows are what it depends on, orange arrows are who uses it. |
| Double-click | Flies into the box. |
| **Unplug** | Takes the selection out and marks what still needs it. |

The panel on the right shows the selection's `README.md`, its pages, its dependencies, its users and
the repository's problems. The page is one HTML file with no network access.

## What counts as a module

A folder whose `CMakeLists.txt` declares a target, with `add_library`, `add_executable` or a
`<prefix>_add_<kind>(NAME ...)` wrapper. A file belongs to the nearest module folder above it. The root
`CMakeLists.txt` owns no files, and a link to one of its targets counts as a link to what that target links.

## Limits

The reading is static. No condition is evaluated, so a target or a link inside an `if()` counts as
present. A link made by a generator expression is not seen, and neither is what a function body
declares. An include that two files could answer at the same distance is left out, and a dependency
on a target that owns no header is never listed as unused. Both lists in `problems` are therefore
lists to look at, and a repository's own layering check stays the gate.

## Extending

Another source of files implements `RepositoryFiles` in `repository_files.py`; another way of showing
the page implements `Window` in `app_window.py`. Both are arguments of `create_map_app`, so neither
needs a change to the commands.
