# Changelog

## Unreleased

- 2026-12-28 — tools: Added `K_LICENSE_FILE_LINES`, the licence rows of a file under another licence than the repository's, which the header checker and the header writer both read (`licence.py`).
- 2026-12-27 — provision: Added `PackageRules`, which gives the build type, the options and the GPUs of the packages a tree links, and `IConsumerTree`, through which it reads the tree (`package_rules.py`).
- 2026-12-27 — provision: Added the download of Intel's OpenCL driver from PyPI to setup where the processor has none and a fragment pins it (`processor_stage.py`).
- 2026-12-27 — provision: Added a `processor` row to doctor, naming the OpenCL driver that makes the processor a SYCL device (`processor_check.py`).
- 2026-12-27 — build_env: Added the fetched OpenCL driver of the processor to the environment of every program a CLI starts (`build_env.py`).
- 2026-12-27 — build_env: Fixed the cached toolchain environment, which kept the device a shell had chosen with SushiSYCL's `SY_DEVICE_FILTER` (`build_env.py`).
- 2026-12-27 — cmake_driver: Added `keep_going` to `compile` and `--keep-going` to the shared `build`, which go on after an error with what does not need the failed step (`keep_going.py`).

## v0.31.0 — 2026-12-27

- 2026-12-27 — hardware_report: Added `full_speed` to a row and to `measurements.csv`, and left slowed rows out of the analysis (breaking): a result stream is version 2, and version 1 is still read (`rules/slow_device.py`).
- 2026-12-27 — hardware_report: Fixed the reason of a skipped row and the facts of a device keeping a user or computer name a program wrote into them (`collect/collector.py`).
- 2026-12-27 — build_env: Changed `StackBuildEnv` to take a `Registry` for `gpu_backends` (breaking); `None`, which meant the registry of the package, is no longer taken (`build_env.py`).
- 2026-12-26 — hardware_report: Fixed a card left out with `--device` being reported as one the benchmarks cannot see (breaking): a report is version 2 and names it, and version 1 is still read (`record/report_file.py`).
- 2026-12-26 — hardware_report: Changed a share below one percent to keep one digit, as 0.03%; the findings had read 0% below half a percent and the page below 0.05% (`analyse/percentage.py`, `assets/format.js`).
- 2026-12-26 — hardware_report: Stopped a benchmark program that writes no new result for `--silence` seconds, 180 by default, and wrote the reason into the report (`source/sushicore/hardware_report/collect/`).
