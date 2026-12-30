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
| [DEVICE_SELECTION](DEVICE_SELECTION/README.md) | Open | One choice of the devices of a machine: what is installed, compiled for, computed on and shared, for every repository that compiles SYCL |
| [DOCS_BUNDLE](DOCS_BUNDLE/README.md) | Shipped | The archive a repository publishes its manual and API reference with, and the producer that writes it |
| [GPU_TOOLKIT_SELECTION](GPU_TOOLKIT_SELECTION/README.md) | Open | Setup installs what each graphics card of this machine needs to run SYCL kernels, on Windows and on Linux, with the CUDA or ROCm release chosen from the card. |
| [HARDWARE_REPORT](HARDWARE_REPORT/README.md) | Open | One file per machine that says what its devices can do and how every kernel ran on them, and the views that compare many of them |
| [MAP](MAP/README.md) | Shipped | The dependency map of a repository, the rules that judge it and the page that draws it |
| [PROVISION](PROVISION/README.md) | Shipped | A Sushi module installs its build tools into one dependency root with setup and checks them with doctor, on any machine. |
| [RELEASE_TRAIN](RELEASE_TRAIN/README.md) | Shipped | How a SushiCore change reaches every Sushi library without a release of each one |
| [STANDALONE_PROVISIONING](STANDALONE_PROVISIONING/README.md) | Shipped | A person who clones one Sushi module can set it up and build it with that module's own setup command, without installing the hub. |
| [SYCL_TOOLCHAINS](SYCL_TOOLCHAINS/README.md) | Open | One choice of SYCL toolchain for a whole build: the table of toolchains, the command that selects one, and what the choice changes in packages, trees and CMake |
| [TREE_VARIANTS](TREE_VARIANTS/README.md) | Open | What a build tree is called: its compiler, its build type and the flags that change what it holds |
| [UNLINKED_CHECKER](UNLINKED_CHECKER/README.md) | Open | One pass over the tracked files that reports unlinked files, docs pages, unincluded C++ headers and unused module-private Python definitions |
<!-- topics:end -->

The backlog is [Remaining work](../backlog/README.md).

Shipped designs are in the archive. The terminal components, the logo and the help screen are
described in the terminal components design spec in the version history.

The JSON event stream and `--describe` were designed for hub, and their design document is in
the SushiStack repository. What this package implements of them is in
[JSON events](../reference/JSON_EVENTS.md).
