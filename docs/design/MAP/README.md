# Map

**Status:** Shipped — 2026-12-28
**About:** The dependency map of a repository, the rules that judge it and the page that draws it
**Modules:** `source/sushicore/map`

## Problem

A repository has a few top folders, tens of modules and thousands of files. SushiEngine has 229
shipped modules and 1450 dependencies between them. Drawn as dots and lines it is a tangle: the
eye cannot follow one line among a thousand, the place of a dot means nothing, and the opening
picture tells nothing about the project.

The second problem is that nobody looks for what the graph could tell. A library no program uses
still compiles and passes its tests. A header only its own test includes looks alive. Neither an agent
nor a person meets such things while working on something else.

## Solution

**Place carries the meaning, and lines are drawn only on request.** A module stands above what it
uses, inside the box of its tier and folder. Selecting a module tints its neighbours; choosing a
finding draws the few lines it is about.

One tree is still read at the depth the zoom allows, as the owner asked: files and modules stay in one
tree, zooming in moves to the next smaller layer, the most abstract level is the farthest and the most
detailed the nearest.

**Rules look at the whole graph and say what they find,** with the line, the reason and the remedy. A
person sees the findings as marks on the map; an agent reads the same ones as text or JSON. The owner
asked for both: people inspect the graph and take charge of the project's order, agents read the text
and advise.

Only a violation fails `--check`. Waste and advice are judgements, and a check that fails on a
judgement is soon switched off.

**The shared check runs only what the source lines prove.** The owner accepted the map as a gate on
the condition that it is reliable and has no false positive. The includes the map resolves were
compared with the ones the compilers recorded for five built repositories, about 61,000 in all: no
include of shipped code led to another file than the compiler read. `module-cycle`, `private-reach`
and `header-cycle` follow from those alone, and are the gate. The tier, undeclared and unused rules
also depend on CMake files read without running CMake, so they stay out of it.

**The owner can accept a finding, with a reason,** in `accepted_findings.toml` below `tools/`. The entry names
the modules or files of one finding and never a pattern, so it hides nothing that appears later. The
known findings of the shared checkers are another list: they shrink towards none and each names a
backlog entry, while an accepted finding is a decision that stands.

## Literature review

The sources were read as abstracts and excerpts, not in full.

| Source | Taken or rejected |
| --- | --- |
| [Ghoniem, Fekete and Castagliola 2005](https://mozart.diei.unipg.it/gd/gd2014/data/uploads/gd2014-fekete-keynote.pdf): beyond about twenty nodes or in dense graphs a matrix reads better than nodes and lines, except for following a path. [A later online study](https://www.cambridge.org/core/journals/network-science/article/understanding-nodelink-and-matrix-visualizations-of-networks-a-largescale-online-experiment/C293136C4761F09D4C2C328E2BC19287) finds a more mixed picture | Taken: the Matrix view for the whole, the Focus view for following a path |
| [Sangal, Jordan, Sinha and Jackson 2005](https://groups.csail.mit.edu/sdg/pubs/2005/oopsla05-dsm.pdf): a dependency matrix with design rules manages the architecture of a large system | Taken: the order of the matrix, and the tier order as a rule |
| [Murphy, Notkin and Sullivan 1995](https://www.cs.ubc.ca/~murphy/papers/rm/fse95.html): compare the intended structure with the one in the source | Taken: `undeclared-dependency`, `unused-dependency`, `upward-dependency` |
| [Architecture smells](https://link.springer.com/article/10.1007/s10664-022-10132-7), and [their evolution in industrial code](https://arxiv.org/pdf/2203.08702): cyclic, hub-like and unstable dependencies | Taken: `module-cycle`, `hub-module`. Martin's instability figure is rejected: it named 17 edges of SushiEngine and none was worth a change |
| [Gall, Hajek and Jazayeri 1998](https://plg.uwaterloo.ca/~migod/846/papers/gall-coupling.pdf): modules released together depend on each other in ways the code hides; [cross-module co-change goes with defects](https://seal.ics.uci.edu/publications/2015MSR.pdf) | Taken: `hidden-coupling`, `busy-base` |
| [Holten 2006](https://research.tue.nl/nl/publications/hierarchical-edge-bundles-visualization-of-adjacency-relations-in/): bundle the lines along the hierarchy | Rejected: every line is still on the screen |
| [RepoGraph](https://arxiv.org/html/2410.14684v2), [LocAgent](https://arxiv.org/html/2503.09089): agents given a graph of the repository solve and locate more | Taken: `brief` and `--json` |

[Tach](https://github.com/tach-org/tach) for Python and dependency-cruiser for JavaScript check
declared boundaries in the same way.

## Design

| Unit | Holds |
| --- | --- |
| `map_builder.py` | The modules, links and includes of the working tree |
| `languages.py`, `source_language.py` | The languages the map reads, each behind the `SourceLanguage` protocol |
| `dependency_analysis.py` | Who depends on whom, chains, circles, what an unplugged module leaves behind |
| `change_history.py` | Which files each commit changed, behind the `ChangeHistory` protocol |
| `evidence.py` | The one thing a rule reads: the graph and the history |
| `finding.py`, `rules/` | `FindingRule`, `RuleCard`, `Finding`, and one file for each rule |
| `problem_finder.py` | The list of rules, which of them are the gate, and what of their findings is kept |
| `accepted_findings.py` | The list of findings the owner keeps, and the findings sorted by it |
| `commands.py`, `map_session.py`, `subcommands/` | The command group, what its commands share, and one file for each command |
| `sushicore/tools/layering/check_module_graph.py` | The gate rules as a shared checker |
| `problem_report.py`, `module_brief.py` | The text and the JSON |
| `map_page.py` | The page: the data and the scripts in one file |

A rule knows neither the terminal nor the page. Its card carries every word a reader sees, so a new
rule appears in the report, the JSON and the window without a change to any of them.

The page has three views behind one shape: `rebuild`, `render` and `reveal`. The focus is one of them
for the code and a button of its own for the reader, because it shows one node and lies over the map
or the matrix, which show all.

| Script | Holds |
| --- | --- |
| `tree.js`, `outline.js` | The tree as received, and as drawn: a lone folder joined to its parent |
| `layers.js` | The reading order: tiers as declared, siblings by the longest chain below them |
| `sheet.js`, `blocks.js` | The box of every node. A module's inside is laid out when it is first opened |
| `relations.js`, `findings.js` | What a node is tied to, and what the rules say about it |
| `map_view.js`, `focus_view.js`, `matrix_view.js` | The three views |
| `focus_page.js` | The text of the focus: the card and the rows beside it |
| `focus_arrows.js` | The shape of the arrows of the focus, computed from the boxes they join |
| `screen.js` | The state, and the views that draw it |
| `journey.js`, `spotlight.js`, `unplug.js` | What a reader does: move, light a finding, take a module out |

The layout is computed, never simulated, so a module is in the same place on every run and a reader
learns where it is. For the same reason a box cannot be dragged: its place would stop meaning what it
says. A module opens on the zoom when its box is wide enough to read its files.

The tests are part of the map, by the owner's word, and hold a place of their own like any other
folder. They are not in the matrix, where a test would add a row that nothing depends on.

Finding marks differ in shape as well as colour, since red and yellow are close for some eyes.

## Phases

| Id | Phase | State |
| --- | --- | --- |
| 1 | One zoomable tree from the top folders to the files | verified |
| 2 | Rules that find violations, waste and advice, for people and agents | verified |
| 3 | A map placed by dependency, with a focus view and a matrix | verified |
| 4 | Accepted findings, and the proven rules in the shared check | verified |

## Open questions

None.
