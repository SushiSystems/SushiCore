# Design map

One topic, one document. Look the topic up here before writing; extend the document that holds
it.

## Topics

<!-- topics:begin -->
| Topic | State | About |
| --- | --- | --- |
| [BACKLOG](BACKLOG/README.md) | Shipped | The backlog commands read and change the entries of a repository's backlog, and keep the store readable after a merge. |
| [BUILD_PURPOSE](BUILD_PURPOSE/README.md) | Open | Whether what a build makes stays on this machine or is given away, and the commands that give it away |
| [BUILD_THROUGHPUT](BUILD_THROUGHPUT/README.md) | Open | Shared CMake policy modules, memory-gated admission, compiler caching and header-preserving package installs for every Sushi C++ repository |
| [COMMIT_GATE](COMMIT_GATE/README.md) | Open | What the commit-msg hook judges in a commit, and what is left to the check command and CI |
| [GPU_TOOLKIT_SELECTION](GPU_TOOLKIT_SELECTION/README.md) | Shipped | Setup installs the CUDA or ROCm release that this machine's own graphics card supports, instead of one release pinned for every machine. |
| [MAP](MAP/README.md) | Shipped | The dependency map of a repository and the page that draws it |
| [PROVISION](PROVISION/README.md) | Shipped | A Sushi module installs its build tools into one dependency root with setup and checks them with doctor, on any machine. |
| [RELEASE_TRAIN](RELEASE_TRAIN/README.md) | Shipped | How a SushiCore change reaches every Sushi library without a release of each one |
| [STANDALONE_PROVISIONING](STANDALONE_PROVISIONING/README.md) | Shipped | A person who clones one Sushi module can set it up and build it with that module's own setup command, without installing the hub. |
| [SYCL_TOOLCHAINS](SYCL_TOOLCHAINS/README.md) | Open | One choice of SYCL toolchain for a whole build: the table of toolchains, the command that selects one, and what the choice changes in packages, trees and CMake |
| [TREE_VARIANTS](TREE_VARIANTS/README.md) | Shipped | A flag that changes what a build tree contains names a tree of its own |
| [UNLINKED_CHECKER](UNLINKED_CHECKER/README.md) | Open | One pass over the tracked files that reports unlinked files, docs pages, unincluded C++ headers and unused module-private Python definitions |
<!-- topics:end -->

The backlog is [Remaining work](../backlog/README.md).

Shipped designs are in the archive. The terminal components, the logo and the help screen are
described in the terminal components design spec in the version history.

The JSON event stream and `--describe` were designed for hub, and their design document is in
the SushiStack repository. What this package implements of them is in
[JSON events](../reference/JSON_EVENTS.md).
