"""Dell's thermal rules for the PowerEdge R760xs, transcribed as data.

Read live on 2026-12-10 from the Installation and Service Manual (ISM) on
dell.com: "Thermal restriction matrix" (Tables 1 to 4 and their notes, the
network-card notes and the extended-ambient restrictions), "Environmental
specifications" (the ASHRAE classes and their altitude slopes) and "System
memory guidelines". The page text is a flattened table; the column order
below is the twin's reconstruction of it, checked against the six builds the
spec computed from a stored copy (all six agree).

Table 3 is the core. Each row is one component; each cell is the warmest
room that component allows in that drive configuration, or ``None`` for "Not
supported". The manual's rule: the configuration's ambient limit is set by
its most limiting component. Every row and every class names its source;
``tests/test_rules.py`` fails on one that does not.

The cells go onto ``twinkit.restrictions.Matrix``: Table 3 as ``max:<°C>``
ceilings (``not-supported`` cells as class cells), and the extended-ambient
exclusions as class cells that refuse A3 and A4.

Pure: imports only ``typing`` and ``twinkit.restrictions`` (itself pure).
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import NOT_SUPPORTED, STD, Cell, EnvClass, Matrix

MATRIX_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xs/r760xs_ism_pub/thermal-restriction-matrix?guid=guid-dab3d66d-ffec-431d-9415-cb42f8fa2302&lang=en-us"  # noqa: E501
ENV_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xs/r760xs_ism_pub/environmental-specifications?guid=guid-33259df4-b619-4e3d-8670-427bc591e4f7&lang=en-us"  # noqa: E501
MEMORY_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r760xs/r760xs_ism_pub/system-memory-guidelines?guid=guid-487d3436-550c-4b5c-b70e-b514e3181670&lang=en-us"  # noqa: E501
PRODUCT_URL = "https://www.dell.com/en-us/shop/dell-poweredge-servers/poweredge-r760xs-rack-server/spd/poweredge-r760xs"  # noqa: E501

T1 = "ISM thermal restriction matrix, Table 1"
T3 = "ISM thermal restriction matrix, Table 3"
T4 = "ISM thermal restriction matrix, Table 4"
NOTES = "ISM thermal restriction matrix, notes"
EXT = "ISM thermal restriction matrix, extended ambient restrictions"
ENV = "ISM, Environmental specifications"
MEM = "ISM, System memory guidelines"
PRODUCT = "dell.com product page"

# --- Drive configurations: Table 3's eight columns, in the page's order -----


class Config(NamedTuple):
    id: str
    label: str
    three_five: bool     # a 3.5-inch chassis: fans capped at 90 % (Table 3 note)
    fans_2_6: str        # Table 4, default fans 2 to 6: "std" | "hpr-silver"
    source: str
    bays35: int          # 3.5-inch drive bays, from the column's label
    bays25: int          # 2.5-inch drive bays, from the column's label

    @property
    def bays(self) -> int:
        return self.bays35 + self.bays25


# The rear module's label gives no count: the product page says "up to 2 x
# 2.5-inch" rear bays, and the twin assumes the module is fitted with both.
REAR_BAYS_25 = 2

CONFIGS = (
    Config("nobp", "No backplane", False, "std", T3, 0, 0),
    Config("8x35", "8 x 3.5-inch SAS", True, "std", T3, 8, 0),
    Config("12x35", "12 x 3.5-inch SAS", True, "hpr-silver", T3, 12, 0),
    Config("12x35r", "12 x 3.5-inch with rear drive module", True, "hpr-silver", T3, 12, REAR_BAYS_25),
    Config("8x25", "8 x 2.5-inch SAS", False, "std", T3, 0, 8),
    Config("8x25n", "8 x 2.5-inch NVMe", False, "hpr-silver", T3, 0, 8),
    Config("16x25", "16 x 2.5-inch SAS", False, "std", T3, 0, 16),
    Config("24x25", "16 x 2.5-inch + 8 x 2.5-inch NVMe", False, "hpr-silver", T3, 0, 24),
)
CONFIG_BY_ID = {c.id: c for c in CONFIGS}
COLS = tuple(c.id for c in CONFIGS)


class Row(NamedTuple):
    """One row of Table 3: the component, Dell's power figure, one cell per column."""

    id: str
    label: str
    power: str                       # as Dell prints it, "" where the row gives none
    cells: tuple[int | None, ...]    # °C per column of CONFIGS; None = "Not supported"
    source: str



CPUS = (
    Row("4514Y", "Xeon 4514Y (5th gen)", "150 W", (45, 40, 35, 35, 40, 40, 40, 40), T3),
    Row("5512U", "Xeon 5512U (5th gen)", "185 W", (45, 40, 35, 35, 40, 40, 40, 40), T3),
    Row("6526Y", "Xeon 6526Y (5th gen)", "195 W", (35, 35, 35, 35, 35, 35, 35, 35), T3),
    Row("6548Y+", "Xeon 6548Y+ (5th gen)", "250 W", (35, 35, 30, 30, 35, 35, 35, 35), T3),
    Row("4509Y", "Xeon 4509Y (4th gen)", "125 W", (45, 40, 35, 35, 40, 40, 40, 40), T3),
    Row("6414U", "Xeon 6414U (4th gen)", "250 W", (35, 35, 30, 30, 35, 35, 35, 35), T3),
)
CPU_WATTS = {"4514Y": 150, "5512U": 185, "6526Y": 195, "6548Y+": 250, "4509Y": 125, "6414U": 250}

DIMMS = (
    Row("96-5200", "96 GB RDIMM 5200", "8.1 W, 1DPC", (35, 35, 30, 30, 35, 35, 35, 35), T3),
    Row("64-5200", "64 GB RDIMM 5200", "7.7 W, 1DPC", (45, 40, 35, 35, 40, 40, 40, 40), T3),
    Row("32-5200", "32 GB RDIMM 5200", "5.1 W, 1DPC", (45, 40, 35, 35, 40, 40, 40, 40), T3),
    Row("64-4800", "64 GB RDIMM 4800", "12 W, 1DPC", (45, 40, 35, 35, 40, 40, 40, 40), T3),
    Row("32-4800", "32 GB RDIMM 4800", "10 W, 1DPC", (45, 40, 35, 35, 40, 40, 40, 40), T3),
)

A2_GPU = Row("a2", "NVIDIA A2 GPU", "", (35, 30, None, None, 35, 35, 30, 30), T3)
BOSS = Row("boss", "BOSS-N1 boot card", "", (35, 35, 35, 35, 35, 35, 35, 35), T3)

CPU_BY_ID = {r.id: r for r in CPUS}
DIMM_BY_ID = {r.id: r for r in DIMMS}
ALL_ROWS = CPUS + DIMMS + (A2_GPU, BOSS)

# --- The footnotes, as named rules -----------------------------------------
A2_SLOTS = (3, 4, 6)          # "Slot priority for the Nvidia A2 GPU is limited to slots 3, 4 and 6" (NOTES)
MAX_GPUS = 2                  # product page: "2 x 75 W SW, LP"
FAN_CAP_35_PCT = 90           # "The fan speed in the 3.5-inch chassis is limited to 90% ..." (T3 note)
HPR_HSK_FROM_W = 185          # HPR heat sink for >= 185 W, and for 12 x 3.5-inch (NOTES, Table 1)
EXT_MAX_CPU_W = 185           # A3/A4: "CPUs above 185 W" not supported (EXT)
EXT_MAX_PCIE_W = 25           # A3/A4: "PCIe cards above 25 W" not supported (EXT)
NUMBER_SOURCES = {
    "A2_SLOTS": NOTES, "MAX_GPUS": PRODUCT, "FAN_CAP_35_PCT": T3, "HPR_HSK_FROM_W": NOTES,
    "EXT_MAX_CPU_W": EXT, "EXT_MAX_PCIE_W": EXT, "CPU_WATTS": T3, "REAR_BAYS_25": PRODUCT,
}


def fan_cap_pct(config: str) -> int:
    """90 in a 3.5-inch chassis, 100 otherwise."""
    return FAN_CAP_35_PCT if CONFIG_BY_ID[config].three_five else 100


def heat_sink(cpu: str, config: str) -> str:
    """'hpr' for processors of 185 W and up and for the 12 x 3.5-inch chassis; 'standard' otherwise."""
    return "hpr" if CPU_WATTS[cpu] >= HPR_HSK_FROM_W or config in ("12x35", "12x35r") else "standard"


def fans(config: str, boss: bool, gpus: int) -> tuple[str, str]:
    """Table 4 (the twin's reading of a flattened table): fan zone 1 and fans 2 to 6.

    Zone 1 is a blank unless a BOSS, a GPU or the rear module is fitted, which
    take an HPR Gold fan there; a GPU or the rear module also takes fans 2 to
    6 to HPR Silver."""
    zone1 = "hpr-gold" if boss or gpus or config == "12x35r" else "blank"
    rest = CONFIG_BY_ID[config].fans_2_6
    if gpus or config == "12x35r":
        rest = "hpr-silver"
    return zone1, rest


# --- The Matrix ---------------------------------------------------------------

CLASSES = (
    EnvClass("A2", 10, 35, 900, 300, ENV),
    EnvClass("A3", 5, 40, 900, 175, ENV),
    EnvClass("A4", 5, 45, 900, 125, ENV),
)
_EXCLUDED = {"A2": Cell(STD, "", EXT), "A3": Cell(NOT_SUPPORTED, "", EXT), "A4": Cell(NOT_SUPPORTED, "", EXT)}

#: The extended-ambient exclusions that the twin's builds can meet, each a
#: part whose A3 and A4 cells refuse.
EXCLUSIONS = {
    "ext:12x35": "12 x 3.5-inch SAS/SATA",
    "ext:rear": "the rear drive",
    "ext:boss": "BOSS (M.2) modules",
    "ext:cpu-over-185": "CPUs above 185 W",
    "ext:pcie-over-25": "PCIe cards above 25 W (the A2 GPU, in the twin's reading)",
    "ext:one-psu": "a single PSU (two are required, redundant)",
}


def _matrix() -> Matrix:
    parts: dict[str, dict[str, Cell]] = {e: dict(_EXCLUDED) for e in EXCLUSIONS}
    ceilings: dict[str, Cell] = {}
    for row in ALL_ROWS:
        for col, cell in zip(COLS, row.cells):
            pid = f"{row.id}@{col}"
            if cell is None:
                ns = Cell(NOT_SUPPORTED, f"{row.label}: Not supported", row.source)
                parts[pid] = {c.id: ns for c in CLASSES}
            else:
                ceilings[pid] = Cell(f"max:{cell}", row.label, row.source)
    return Matrix(
        product="PowerEdge R760xs",
        source="Installation and Service Manual, thermal restriction matrix, read 2026-12-10",
        classes=CLASSES, parts=parts, ceilings=ceilings,
    )


RESTRICTIONS = _matrix()

# --- A build ----------------------------------------------------------------


class Build(NamedTuple):
    cpu: str = "4514Y"
    dimm: str = "32-5200"
    config: str = "nobp"
    boss: bool = False
    gpus: int = 0        # NVIDIA A2 cards, 0 to 2
    psus: int = 2


def check(build: Build) -> Build:
    for name, value, allowed in (("cpu", build.cpu, CPU_BY_ID), ("dimm", build.dimm, DIMM_BY_ID),
                                 ("config", build.config, CONFIG_BY_ID)):
        if value not in allowed:
            raise KeyError(f"{name} {value}")
    if build.gpus not in range(MAX_GPUS + 1):
        raise KeyError(f"gpus {build.gpus}")
    if build.psus not in (1, 2):
        raise KeyError(f"psus {build.psus}")
    return build


def parts_of(build: Build) -> list[tuple[str, Row]]:
    """The build's Table 3 parts, as (matrix part id, row), in the order the twin names them."""
    build = check(build)
    out = [(f"{build.cpu}@{build.config}", CPU_BY_ID[build.cpu]), (f"{build.dimm}@{build.config}", DIMM_BY_ID[build.dimm])]
    if build.gpus:
        out.append((f"a2@{build.config}", A2_GPU))
    if build.boss:
        out.append((f"boss@{build.config}", BOSS))
    return out


def exclusions_of(build: Build) -> list[str]:
    """The extended-ambient exclusions this build meets (each keeps it out of A3 and A4)."""
    out = []
    if build.config in ("12x35", "12x35r"):
        out.append("ext:12x35")
    if build.config == "12x35r":
        out.append("ext:rear")
    if build.boss:
        out.append("ext:boss")
    if CPU_WATTS[build.cpu] > EXT_MAX_CPU_W:
        out.append("ext:cpu-over-185")
    if build.gpus:
        out.append("ext:pcie-over-25")
    if build.psus == 1:
        out.append("ext:one-psu")
    return out
