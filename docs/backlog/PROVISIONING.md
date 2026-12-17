# Provisioning

| ID | Pri | State | Title | Done when | Blocked by | Source | Origin | Opened |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B-10 | P2 | open | Rewrite the build caches and the local configuration to the new root | the migration rewrites the build caches and each module's `cli/config.local.toml`, so the link at the old path can go |  | `docs/design/PROVISION/README.md` |  | 2026-10-19 |
| B-11 | P2 | open | Lay toolchains out by version | toolchains install under `toolchains/<name>/<version>/` |  | `docs/design/PROVISION/README.md` |  | 2026-10-19 |
| B-15 | P2 | open | Move the build, test, package and deploy scaffold here | the scaffold the AI and BLAS command lines each carry in their `cli/.../services/project.py` lives in this package |  | `docs/design/PROVISION/README.md` |  | 2026-10-19 |
| B-16 | P2 | open | Remove `StackConfig.standalone_deps_dir` | `source/sushicore/stack_config.py` lacks it, one release after its last override is gone |  |  |  | 2026-10-19 |
| B-54 | P2 | open | Provision every GPU vendor on a machine | `detect_gpu_vendor` returns every vendor present and the registry provisions a backend for each; a machine with an NVIDIA card and an AMD iGPU provisions only… |  |  |  | 2026-10-19 |
| B-93 | P2 | open | Install winget packages through the winget manager in install_deps_step | install_deps_step.py builds no winget command line of its own |  | `source/sushicore/provision/install_deps_step.py` |  | 2026-11-17 |
| B-98 | P3 | open | Prove the apt name translation in the adaptivecpp non-apt test again | the test uses a manager whose translate_apt changes a name and asserts the changed name |  | `tests/provision/toolchains/test_adaptivecpp.py` |  | 2026-11-17 |
| B-101 | P2 | open | Carry licence consent through the CUDA install chain instead of the GpuStage gate | the toolkit locator and vendor take the consent and RedistToolkitInstaller refuses without it |  | `source/sushicore/provision/gpu_stage.py` |  | 2026-11-17 |
| B-104 | P3 | open | Preview the transitively pinned libraries in a setup dry run | setup --dry-run lists a library pinned only by an unfetched library, read from its remote tag without cloning |  | `source/sushicore/provision/sushi_setup.py` |  | 2026-11-17 |
| B-140 | P2 | open | Resolve the workspace of link and unlink with the pointer ModuleConfig and StackConfig use | link, unlink, ModuleConfig and StackConfig resolve one workspace through one function |  | `source/sushicore/provision/link_command.py` |  | 2026-11-21 |
| B-141 | P2 | open | Read a dependency's fragment through the module's fragment key, not only the default path | pin_chain and closure_walk read the fragment path module_manifest names |  | `source/sushicore/provision/pin_chain.py` |  | 2026-11-21 |
| B-250 | P2 | open | A package reinstall from an edited working tree rebuilds every consumer object | A reinstall whose public headers are byte-identical leaves their timestamps alone, and one from uncommitted sources is refused or named |  | `source/sushicore/provision/sushi_packages/package_builder.py` |  | 2026-12-17 |
