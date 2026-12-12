"""Dell's rules for the PowerEdge R760xd2, transcribed as data.

Everything here was read on 2026-12-10 from Dell's online Installation and
Service Manual (ISM) for the R760xd2 on dell.com/support:

* "Thermal restriction matrix": Table 3 (air-cooled, non-GPU) and Table 4
  (GPU/FPGA), and the notes under them.
* "Thermal air restrictions": the list for fresh air, ASHRAE A3 and A4.
* "Environmental specifications": Tables 1 to 3 (A2, A3, A4 ranges and the
  altitude slope of each class).
* "PSU specifications": the low-line outputs.

The technical guide (delltechnologies.com PDF) refused us with HTTP 403 and
was not read; nothing here comes from it.

The rules are held as a :class:`twinkit.restrictions.Matrix`, the shared
type every server twin uses (docs/THERMAL_RESTRICTIONS.md). A cell's
``table`` names where it was read.

How Table 3 was read. The online page flattens the table: four cells per
processor row under the headers "Configuration 1, 2, 3" and four rear
storage options (4 x 3.5-inch SAS/SATA; 4 x 2.5-inch NVMe in a carrier
adapter; 2 x 2.5-inch; 2 x 2.5-inch). The twin reads the four cells as
configuration 1 with each of its two rear options, then configuration 2,
then configuration 3. That reading agrees with the note "Maximum CPU TDP
supported is 185 W in configuration 2 and configuration 3" (the 165 W and
185 W rows are NA in the first two cells only) and with Table 4, whose only
supported cell is the last ("GPUs are supported only in Configuration 3").
The pairing of configurations to rear options is the twin's reading of the
flattened header, and README.md says so.

Pure: imports only ``typing`` and ``twinkit.restrictions``.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import (
    NOT_SUPPORTED,
    STD,
    Cell,
    EnvClass,
    Matrix,
)

MATRIX_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xd2/r760xd2_ism/thermal-restriction-matrix?guid=guid-c6af7863-312b-4630-9e37-d07fa0a897a9&lang=en-us"  # noqa: E501
AIR_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xd2/r760xd2_ism/thermal-air-restrictions?guid=guid-dea64346-b5ce-4f91-9f64-69a2b8c76ce4&lang=en-us"  # noqa: E501
ENV_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xd2/r760xd2_ism/environmental-specifications?guid=guid-e105174b-330d-4ae9-b6a8-f5aaf2990492&lang=en-us"  # noqa: E501
PSU_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xd2/r760xd2_ism/psu-specifications?guid=guid-953e0e4d-39e4-4f1c-889f-f185165427ee&lang=en-us"  # noqa: E501
FAN_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xd2/r760xd2_ism/cooling-fan-specifications?guid=guid-4e63b8b1-e9b4-4072-8b04-f6491c460911&lang=en-us"  # noqa: E501
DRIVES_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xd2/r760xd2_ism/drives?guid=guid-68ff9dff-4378-4dff-be3b-8b15ea2364bc&lang=en-us"  # noqa: E501
INSIDE_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xd2/r760xd2_ism/inside-the-system?guid=guid-5482d220-584d-40f9-9bb0-eca419561b3b&lang=en-us"  # noqa: E501
PRODUCT_URL = "https://www.dell.com/en-us/shop/ipovw/poweredge-r760xd2"

T3 = "ISM thermal restriction matrix, Table 3 (air-cooled, non-GPU)"
T4 = "ISM thermal restriction matrix, Table 4 (GPU/FPGA)"
NOTES = "ISM thermal restriction matrix, notes"
AIR = "ISM thermal air restrictions (fresh air, A3, A4)"
ENV = "ISM environmental specifications"


class Config(NamedTuple):
    """One column of Table 3: a configuration and its rear storage."""

    id: str
    configuration: int
    label: str
    rear: str            # the rear module as Table 3's header names it
    rear_kind: str       # "hdd" (3.5-inch SAS/SATA) or "ssd" (2.5-inch NVMe)
    rear_drives: int
    figure: str          # the ISM "Inside the system" figure the twin pairs it with


CONFIGS: tuple[Config, ...] = (
    Config("cfg1-4x35", 1, "Configuration 1, rear 4 x 3.5-inch SAS/SATA",
           "4 x 3.5 inch SAS/SATA", "hdd", 4,
           "Figure 1: 3 x PCIe low-profile slots with 4 x 3.5-inch SAS/SATA or 4 x 2.5-inch NVMe drives"),
    Config("cfg1-4x25", 1, "Configuration 1, rear 4 x 2.5-inch NVMe in carriers",
           "4 x 2.5 inch NVMe in Carrier Adapter", "ssd", 4,
           "Figure 1: 3 x PCIe low-profile slots with 4 x 3.5-inch SAS/SATA or 4 x 2.5-inch NVMe drives"),
    Config("cfg2", 2, "Configuration 2, rear 2 x 2.5-inch NVMe",
           "2 x 2.5 inch", "ssd", 2,
           "Figure 5: 5 x PCIe low-profile slots with 2 x 2.5-inch NVMe drives"),
    Config("cfg3", 3, "Configuration 3, rear 2 x 2.5-inch NVMe, full-height riser",
           "2 x 2.5 inch", "ssd", 2,
           "Figure 8: 2 x PCIe low-profile slots and 2 x PCIe FH/FL riser with 2 x 2.5-inch NVMe drives"),
)
CONFIG_BY_ID = {c.id: c for c in CONFIGS}
CONFIG_IDS = tuple(c.id for c in CONFIGS)

#: Table 3's processor rows, in watts. The table has no other rows.
TDPS: tuple[int, ...] = (125, 150, 165, 185)
#: "Maximum CPU TDP supported is 185 W in configuration 2 and configuration 3."
MAX_TDP_W = 185

#: Table 3: which processor rows are NA in which configuration. Every other
#: cell reads "STD Fan / 2U STD HSK" with "35°C (95°F)".
_T3_NA = {(165, 1), (185, 1)}

#: The room temperatures the twin offers, °C. The class is the lowest whose
#: sea-level maximum reaches the room.
ROOMS_C: tuple[int, ...] = (25, 30, 35, 40, 45)

GPUS = ("none", "a2")
DIMMS_GB = (64, 96)
BOSS = ("none", "480", "960")
PSUS = (1, 2)


def _cpu_cells(tdp: int, cfg: Config) -> dict[str, Cell]:
    if (tdp, cfg.configuration) in _T3_NA:
        na = Cell(NOT_SUPPORTED,
                  f"Table 3 reads NA for {tdp} W in {cfg.label}; "
                  "\"Maximum CPU TDP supported is 185 W in configuration 2 and configuration 3\"",
                  T3)
        return {"A2": na, "A3": na, "A4": na}
    ok = Cell(STD, "STD fan, 2U standard heat sink, 35 °C (95 °F)", T3)
    a4 = (Cell(NOT_SUPPORTED, "\"CPU TDP equal or greater than 185 W are not supported\" (A4)", AIR)
          if tdp >= 185 else Cell(STD, "not excluded by the A4 list", AIR))
    return {"A2": ok, "A3": Cell(STD, "not excluded by the A3 list", AIR), "A4": a4}


def _hot(note: str) -> dict[str, Cell]:
    """A part the fresh-air, A3 and A4 list refuses outright."""
    cell = Cell(NOT_SUPPORTED, note, AIR)
    return {"A3": cell, "A4": cell}


def _build_matrix() -> Matrix:
    parts: dict[str, dict[str, Cell]] = {}
    ceilings: dict[str, Cell] = {}
    for cfg in CONFIGS:
        for tdp in TDPS:
            parts[f"cpu{tdp}@{cfg.id}"] = _cpu_cells(tdp, cfg)
        parts[f"rear@{cfg.id}"] = {
            "A2": Cell(STD, f"rear {cfg.rear}", T3),
            **_hot("\"Rear storage module is not supported.\""),
        }
        if cfg.configuration == 3:
            parts[f"gpu-a2@{cfg.id}"] = {
                "A2": Cell("max:30", "Low-profile A2 GPUs are supported up to 30 °C (86 °F)", T4),
                **_hot("\"GPU and FPGA are not supported.\""),
            }
        else:
            refused = Cell(NOT_SUPPORTED, "GPUs are supported only in Configuration 3", T4)
            parts[f"gpu-a2@{cfg.id}"] = {"A2": refused, "A3": refused, "A4": refused}
        boss_960 = {
            "A2": Cell("max:30" if cfg.configuration in (2, 3) else STD,
                       "the 960 GB BOSS module in configurations 2 and 3 needs a 30 °C ambient"
                       if cfg.configuration in (2, 3) else "BOSS-N1", NOTES),
            **_hot("\"BOSS-N1 (M.2) module is not supported.\""),
        }
        parts[f"boss-960@{cfg.id}"] = boss_960
    parts["boss-480"] = {"A2": Cell(STD, "BOSS-N1", NOTES),
                         **_hot("\"BOSS-N1 (M.2) module is not supported.\"")}
    parts["psu-single"] = {"A2": Cell(STD, "one PSU", ENV),
                           **_hot("\"Two PSUs are required in redundant mode.\"")}
    ceilings["dimm-96"] = Cell("max:30", "96 GB memory in all configurations needs a 30 °C ambient", NOTES)
    return Matrix(
        product="PowerEdge R760xd2",
        source="Dell PowerEdge R760xd2 Installation and Service Manual, online, read 2026-12-10",
        classes=(
            EnvClass("A2", 10, 35, 900, 300, f"{ENV}, Table 1"),
            EnvClass("A3", 5, 40, 900, 175, f"{ENV}, Table 2"),
            EnvClass("A4", 5, 45, 900, 125, f"{ENV}, Table 3"),
        ),
        parts=parts,
        ceilings=ceilings,
    )


RESTRICTIONS = _build_matrix()

#: The low-line output of each mixed-mode supply ("PSU specifications"):
#: 1100 W and 1400 W units give 1050 W at 100 to 120 V; the HLAC units do not
#: run on low line at all.
PSU_LOW_LINE_W = {"1100 W Titanium": 1050, "1400 W Platinum": 1050, "1400 W Titanium": 1050,
                  "700 W HLAC Titanium": None, "1800 W HLAC Titanium": None}


class Build(NamedTuple):
    """What the reader picks. Ids are the ones ``GET /api/options`` lists."""

    tdp: int = 125
    config: str = "cfg1-4x35"
    rear: bool = True
    gpu: str = "none"
    dimm_gb: int = 64
    boss: str = "none"
    psus: int = 2
    room_c: int = 35


def check(build: Build) -> Build:
    """The build, or ``KeyError`` naming the first id the tables do not know."""
    if build.tdp not in TDPS:
        raise KeyError(f"tdp {build.tdp}")
    if build.config not in CONFIG_BY_ID:
        raise KeyError(f"config {build.config}")
    if build.gpu not in GPUS:
        raise KeyError(f"gpu {build.gpu}")
    if build.dimm_gb not in DIMMS_GB:
        raise KeyError(f"dimm {build.dimm_gb}")
    if build.boss not in BOSS:
        raise KeyError(f"boss {build.boss}")
    if build.psus not in PSUS:
        raise KeyError(f"psus {build.psus}")
    if build.room_c not in ROOMS_C:
        raise KeyError(f"room {build.room_c}")
    return build


def parts_of(build: Build) -> list[str]:
    """The matrix part ids a build is made of, processor first."""
    cfg = build.config
    parts = [f"cpu{build.tdp}@{cfg}"]
    if build.rear:
        parts.append(f"rear@{cfg}")
    if build.gpu == "a2":
        parts.append(f"gpu-a2@{cfg}")
    if build.dimm_gb == 96:
        parts.append("dimm-96")
    if build.boss == "480":
        parts.append("boss-480")
    elif build.boss == "960":
        parts.append(f"boss-960@{cfg}")
    if build.psus == 1:
        parts.append("psu-single")
    return parts


def class_for_room(room_c: float) -> str:
    """The lowest class whose sea-level maximum reaches the room."""
    for cls in sorted(RESTRICTIONS.classes, key=lambda c: c.max_c):
        if cls.max_c >= room_c:
            return cls.id
    return ""


PART_NAMES = {
    "cpu": "processor", "rear": "rear drive module", "gpu-a2": "NVIDIA A2 GPU",
    "dimm-96": "96 GB DIMMs", "boss-480": "480 GB BOSS-N1", "boss-960": "960 GB BOSS-N1",
    "psu-single": "a single PSU",
}


def part_name(part: str) -> str:
    """A reader's name for a matrix part id."""
    head = part.split("@")[0]
    if head.startswith("cpu"):
        return f"{head[3:]} W processors"
    return PART_NAMES.get(head, head)
