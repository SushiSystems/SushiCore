# Map

**Status:** Shipped — 2026-12-22
**About:** The dependency map of a repository and the page that draws it
**Modules:** `source/sushicore/map`

## Problem

A repository has a few top folders, tens of modules and thousands of files. A picture of all of
them at once is unreadable, and a picture of the modules alone hides what is inside them. Separate
views for folders, modules and files lose the reader's place at every switch.

## Solution

One tree, read at the depth the zoom allows. Farthest out the map shows the top folders; zooming
in opens a folder into its modules, a module into its folders and a folder into its files. The
picture is drawn as a graph: dots, thin lines and names, on a dark ground.

The owner's words: "file ile modules aynı ağaçta olsun, aynı eskisi gibi, büyüttükçe bir küçük
katmana geçsin, en uzakta en soyut, en yakında en atomik düzeyde".

## Literature review

The box view this page replaces opened a folder once it covered enough of the screen; that rule is
kept. The look follows the graph view of Obsidian: dots and hairlines, a selection that lights its
neighbours. The repulsion and spring placement follows Fruchterman and Reingold, "Graph drawing by
force-directed placement", 1991, run separately inside each open folder so that no edge can pull a
file out of its module.

## Design

| Unit | Holds |
| --- | --- |
| `tree.js` | The folder, module and file tree as the page receives it |
| `outline.js` | The tree as it is drawn: hidden tests left out, a folder with one folder in it joined to it |
| `nest.js` | A circle for every drawn node, its children placed inside it |
| `levels.js` | The scale at which each node opens, and how far it has faded in |
| `graph.js` | The edges between the nodes that are closed at the current scale |
| `renderer.js` | What of the map is on screen, and the order its layers are drawn in |
| `grounds.js`, `edges.js`, `dots.js`, `labels.js` | One layer each: the circles of open nodes, the lines, the dots of closed nodes, the names where there is room |
| `ink.js` | The colours the layers share |
| `hit_test.js` | The node under the pointer in the last frame |
| `navigation.js` | The view a node or the whole map is read in, and the flight there |

A node's circle is as large as what it holds, so it keeps its place at every zoom. A node opens
when its circle reaches a size on screen, and never before the node above it. Each depth also needs
more zoom than the one above, so that the fitted picture shows the top folders only. An edge is
drawn between the deepest closed nodes that hold its ends.

The placement is computed bottom up and is the same on every run, which lets a dragged node keep its
offset from its folder.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | One zoomable tree from the top folders to the files | verified |

## Open questions

None.
