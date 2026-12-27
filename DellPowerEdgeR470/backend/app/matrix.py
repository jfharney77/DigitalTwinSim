"""Dell's thermal tables for the PowerEdge R470, transcribed as data.

Everything here is a transcription, not a model. Sources, read 2026-12-10
(``sources.json``):

* *R470 Installation and Service Manual*, "Thermal restriction matrix" page
  on dell.com: Table 2 (heat sink by processor TDP), Table 3 (thermal
  restriction matrix, non-GPU: fan per processor and front storage
  configuration, every row at 35 °C) and the notes under Tables 2 to 4.
* The same manual's "Thermal air restrictions" page: the processor TDP above
  which each storage configuration is not supported at ASHRAE A3 and A4.
  Read through a fetch tool that summarised the rows (2026-12-10 and again
  2026-12-12); the TDP figures and the quoted condition lines are its
  reading, not one made by eye.
* Dell's US configurator for the processors on sale and their TDPs, and the
  three ambient options (A2 35 °C, A3 40 °C, A4 45 °C).

The table is held as a shared ``twinkit.restrictions.Matrix`` per front
cage (``MATRICES``), each cell naming its table. The altitude slope each
class needs is ASHRAE's class definition (1 °C per 300 m above 900 m), not a
figure read from Dell's R470 manual, whose environmental page returned no
content; the twin judges at sea level only and says so.

Pure: no I/O, no clock, no randomness.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import NOT_SUPPORTED, STD, Cell, EnvClass, Matrix

MANUAL_MATRIX_URL = (
    "https://www.dell.com/support/manuals/en-us/poweredge-r470/r470_ism/thermal-restriction-matrix"
    "?guid=guid-54a39d03-bc26-480a-9e09-283c90e54af1&lang=en-us"
)
MANUAL_AIR_URL = (
    "https://www.dell.com/support/manuals/en-us/poweredge-r470/r470_ism/thermal-air-restrictions"
    "?guid=guid-f0e43fcb-300e-434a-8b19-f90e441f935d&lang=en-us"
)
STORE_URL = "https://www.dell.com/en-us/shop/ipovw/poweredge-r470"

T2 = "R470 ISM, Table 2: Processor and heat sink matrix"
T3 = "R470 ISM, Table 3: Thermal restriction matrix (non-GPU)"
T_AIR_A3 = "R470 ISM, Thermal air restrictions: ASHRAE A3 (summarised read)"
T_AIR_A4 = "R470 ISM, Thermal air restrictions: ASHRAE A4 (summarised read)"
T_ASHRAE = "ASHRAE class definition (not read from Dell's R470 manual); maximum from Dell's configurator"

HPR = "fan:hpr-silver"
FAN_TIERS = ("hpr-silver",)


class Cpu(NamedTuple):
    model: str
    kind: str        # "P" or "E"
    cores: int
    tdp_w: int       # the configurator's TDP and Table 3's


#: Every processor on Dell's US configurator, 2026-12-10.
CPUS: tuple[Cpu, ...] = (
    Cpu("6503P", "P", 8, 135),
    Cpu("6505P", "P", 12, 150),
    Cpu("6507P", "P", 8, 150),
    Cpu("6511P", "P", 16, 150),
    Cpu("6517P", "P", 16, 190),
    Cpu("6724P", "P", 16, 210),
    Cpu("6521P", "P", 24, 225),
    Cpu("6731P", "P", 32, 245),
    Cpu("6730P", "P", 32, 250),
    Cpu("6527P", "P", 24, 255),
    Cpu("6737P", "P", 32, 270),
    Cpu("6741P", "P", 48, 300),
    Cpu("6747P", "P", 48, 330),
    Cpu("6761P", "P", 64, 350),
    Cpu("6767P", "P", 64, 350),
    Cpu("6781P", "P", 80, 350),
    Cpu("6787P", "P", 86, 350),
    Cpu("6710E", "E", 64, 205),
    Cpu("6756E", "E", 128, 225),
    Cpu("6731E", "E", 96, 250),
    Cpu("6740E", "E", 96, 250),
    Cpu("6746E", "E", 112, 250),
    Cpu("6766E", "E", 144, 250),
    Cpu("6780E", "E", 144, 330),
)
CPU = {c.model: c for c in CPUS}


class Cage(NamedTuple):
    id: str
    label: str
    #: The standard-fan TDP ceiling one of Dell's notes under Table 4 states
    #: for this cage, or None where no note names it.
    note_std_fan_w: int | None
    a3_max_w: int
    a4_max_w: int


#: Table 3's five storage columns, in the manual's order.
CAGES: tuple[Cage, ...] = (
    Cage("e3s-8", "8 x EDSFF E3.S NVMe (front I/O, cold aisle)", 250, 225, 185),
    Cage("e3s-16", "16 x EDSFF E3.S NVMe", None, 225, 185),
    Cage("sff-8", "8 x 2.5-inch SAS/SATA/NVMe", 250, 225, 185),
    Cage("sff-10", "10 x 2.5-inch SAS/SATA", 225, 185, 165),
    Cage("lff-4", "4 x 3.5-inch SAS/SATA with rear 2 x E3.S", None, 185, 165),
)
CAGE = {c.id: c for c in CAGES}

#: Table 3, transcribed: the fan each processor needs in each column, in
#: the column order above. "S" is STD, "H" is HPR SLVR. Every row is 35 °C.
#: 6503P is on the configurator and not in the table.
_T3 = {
    "6780E": "HHHHH", "6766E": "SSSHS", "6756E": "SSSSS", "6746E": "SSSHS",
    "6740E": "SSSHS", "6731E": "SSSHS", "6710E": "SSSSS", "6787P": "HHHHH",
    "6767P": "HHHHH", "6747P": "HHHHH", "6737P": "HHHHH", "6730P": "SSSHS",
    "6527P": "HHHHH", "6724P": "SSSSS", "6517P": "SSSSS", "6505P": "SSSSS",
    "6507P": "SSSSS", "6781P": "HHHHH", "6761P": "HHHHH", "6741P": "HHHHH",
    "6731P": "SSSSS", "6521P": "SSSSS", "6511P": "SSSSS",
}

#: Table 2 and the notes under Tables 3 and 4.
EXTENDED_HSK_MAX_W = 250     # "Extend HSK <=250 W"; "Extended heatsink and shroud can support CPU TDP up to 250 W."
REMOTE_HSK_ABOVE_W = 250     # "Remote HSK >250 W"
HPR_AND_REMOTE_AT_W = 350    # "Remote heatsink and HPR SLVR fan is required for 350 W CPU TDP ..."

NOTE_HSK = "Extended heatsink and shroud can support CPU TDP up to 250 W."
NOTE_350 = "Remote heatsink and HPR SLVR fan is required for 350 W CPU TDP supporting at 35°C ambient temperature."
NOTE_E3S = "System can support CPU TDP up to 250 W with extended heatsink and STD fan in 8x EDSFF E3.S cold aisle config"
NOTE_SFF10 = "System can support CPU TDP up to 225 W with extended heatsink and STD fan in 10 x 2.5-inch SAS/SATA config at 35°C ambient temperature."

#: The warm-room page's conditions this twin asks about, at both A3 and A4.
#: The lines are as the summarised read gave them (2026-12-12).
WARM_RDIMM_REFUSED_GB = 128
NOTE_WARM_DIMM = "128G or greater capacity RDIMMs are not supported."
NOTE_WARM_GPU = "GPU cards are not supported. DPU is not supported."
NOTE_WARM_PSU = "Two PSUs are required in redundant mode."
WARM_CONDITIONS = (
    f"no RDIMM of {WARM_RDIMM_REFUSED_GB} GB or more",
    "no GPU or DPU",
    "two PSUs in redundant mode",
)
#: Lines on the same page the twin does not ask about, per class.
WARM_NOT_ASKED = {
    "A3": "peripheral cards over 25 W or not Dell-qualified, 85 °C optics or DAC",
    "A4": "peripheral cards over 25 W or not Dell-qualified, 85 °C optics or DAC, BOSS-N1",
}

AMBIENTS = ("A2", "A3", "A4")
CLASSES = (
    EnvClass("A2", 10, 35, 900, 300, T_ASHRAE),
    EnvClass("A3", 5, 40, 900, 175, T_ASHRAE),
    EnvClass("A4", 5, 45, 900, 125, T_ASHRAE),
)


def _cell(model: str, cage: Cage, column: int, cls: str) -> Cell:
    """One cell: Table 3's fan at A2; at A3 and A4 the same fan, or not
    supported above the air-restriction page's processor limit."""
    fan = STD if _T3[model][column] == "S" else HPR
    if cls == "A2":
        return Cell(fan, "35 °C", T3)
    limit = cage.a3_max_w if cls == "A3" else cage.a4_max_w
    table = T_AIR_A3 if cls == "A3" else T_AIR_A4
    if CPU[model].tdp_w > limit:
        return Cell(NOT_SUPPORTED, f"CPU above {limit} W not supported", table)
    return Cell(fan, f"CPU <= {limit} W; no RDIMM of 128 GB or more, no GPU, two PSUs", table)


def _matrix(column: int, cage: Cage) -> Matrix:
    return Matrix(
        product=f"PowerEdge R470, {cage.label}",
        source="Dell PowerEdge R470 Installation and Service Manual (dell.com HTML), read 2026-12-10",
        classes=CLASSES,
        parts={m: {c: _cell(m, cage, column, c) for c in AMBIENTS} for m in _T3},
        ceilings={},
        fan_tiers=FAN_TIERS,
    )


#: One matrix per front cage: the manual's table splits by storage column.
MATRICES: dict[str, Matrix] = {cage.id: _matrix(i, cage) for i, cage in enumerate(CAGES)}


def in_table(model: str) -> bool:
    return model in _T3


def table_fan(model: str, cage_id: str) -> str:
    """Table 3's cell: "std" or "fan:hpr-silver". KeyError when not listed."""
    return MATRICES[cage_id].parts[model]["A2"].verdict
