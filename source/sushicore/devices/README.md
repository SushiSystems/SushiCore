# devices

Holds one choice of the devices of a machine: which are installed for, compiled for, computed on and
given a part of divided work. It installs nothing, compiles nothing and asks no driver. The design is
[DEVICE_SELECTION](../../../docs/design/DEVICE_SELECTION/README.md).

Setup and the build read the levels. A running program does not: it uses every device it holds
kernels for, so `main`, `use` and `share` are kept and change nothing there yet.

**Depends on:** `sushicore.errors` and `sushicore.environment`.

## Entry points

`provision/machine_devices.py` gives the reader for this machine:

```python
from sushicore.devices import DeviceLevel
from sushicore.provision.machine_devices import machine_selection

selection = machine_selection("windows", print).read()
selection.main()                            # the device work goes to when nobody says where
selection.at_least(DeviceLevel.USE)         # the devices a program computes on
selection.architectures("amd")              # what kernels are compiled for, such as ("gfx1200",)
```

| Module | Holds |
| --- | --- |
| `machine_device.py`, `device_kind.py` | `MachineDevice`, one device as its driver describes it, and whether two descriptions are one device |
| `device_level.py`, `device_setting.py` | The levels `off`, `build`, `use` and `share`, each including the one before it, and the words a person sets a device to: a level, `main` or `auto` |
| `device_source.py` | `DeviceSource`, the port that lists devices, and the two ways to join sources. The adapter of each maker is in `provision/gpu/` |
| `device_name.py`, `target_architecture.py` | What a typed word fits: a maker, a kind, an architecture, an address, the start of an id, or a part of a name. `word_for` goes the other way and gives the first of its kind, its model, its architecture, its address and its id that fits the device alone, or else its name |
| `selection_rule.py` | `SelectionRule`, the port that gives levels, and `pick_main`, the order of the main device |
| `automatic_rule.py`, `chosen_rule.py`, `named_rule.py`, `every_device_rule.py` | The rules: nobody chose, a stored choice, a run that names its devices, and every device |
| `device_choice.py`, `choice_text.py`, `choice_store.py` | What a person chose, its text form, and the store in a file |
| `choice_editor.py`, `device_board.py` | One change to a choice, by name or by device, and the state of a picker |
| `device_selection.py` | `DeviceSelection`, the devices with their levels |
| `selection_reader.py` | `SelectionReader`, which takes the strongest choice there is |
| `kernel_targets.py` | `KernelTargets`, the GPU architectures a build compiles for, and its text, such as `amd:gfx1200;nvidia:sm_86`. `targets_of` takes the GPUs at `build` or above that a toolkit here serves |
| `maker_toolkit.py`, `device_toolkits.py` | `MakerToolkit`, what kernels for one maker's GPUs need and where one that serves them is, and `DeviceToolkits`, the port that knows it. `provision/registered_toolkits.py` answers for this machine |
| `device_source_memory.py`, `choice_store_memory.py`, `device_toolkits_memory.py` | The in-memory forms a test passes |

`<cli> devices` is the [command](../../../docs/reference/COMMAND_SURFACE.md#the-devices) a person uses.

## Where a level comes from

`SUSHI_DEVICES` is stronger than the file, and the file is stronger than the automatic rule. The
variable is a list of names, such as `3080,9060`: those devices are at `share`, the first is the main
one, and the rest are `off`. An architecture in it that no device has is compiled for. The words `auto`
and `all` stand for the automatic rule and for every device.

The automatic rule puts every device at `share`, except a GPU inside a processor that has a card beside
it, which is `off`. The main device is a card before a GPU inside a processor, that before the
processor, and among equals the one with the most memory.

A main device whose level is below `use` gives its role to the next one in that order.

## The file `devices.txt`

UTF-8 text in `~/.sushisystems`, one word and its value to a line; empty lines mean nothing. The first
line is the version.

```
format_version 1

device
kind card
maker nvidia
name NVIDIA GeForce RTX 3080
architecture sm_86
memory_bytes 10737418240
uuid 11111111222233334444555555555555
pci 0000:01:00.0
level use
main
end

architecture_only amd gfx1200
```

| Line of a device | Holds |
| --- | --- |
| `kind` | `card`, `integrated` or `cpu`; required |
| `name` | The name on the box; required |
| `maker` | `nvidia`, `amd` or `intel`; absent for a processor |
| `architecture` | What a kernel is compiled for; absent where there is none to name |
| `memory_bytes`, `uuid`, `pci` | What the driver states; the UUID as 32 lower-case digits, the address with its domain |
| `level` | `off`, `build`, `use` or `share`; absent where only the main device was chosen |
| `main` | A word alone, in one device at most |

`architecture_only` names a maker and an architecture to compile for that no device has.

| Version | What the reader does |
| --- | --- |
| 1 | Reads it |
| newer | Refuses it with both versions; `SelectionReader` says so in one line and uses the automatic rule |

A line that is not in the form is refused with its number, and a device without its kind or its name
with the number of its `end`. Either is treated as a newer version is.

## The samples

`samples/` holds machines with a choice, a run and the levels they have to give. A sample has the
sections `about`, `machine`, `expected` and, where it has them, `choice` and `run`; `machine` is written
as the devices of a choice are. The tests here read them, and any other reader of the file is tested on
the same samples.
