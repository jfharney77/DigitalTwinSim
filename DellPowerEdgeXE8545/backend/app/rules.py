"""Dell's rules for the PowerEdge XE8545, transcribed as data.

Read on 2026-12-22 from the **Dell EMC PowerEdge XE8545 Technical Guide, Rev.
A02, December 2021** (i.dell.com PDF, text extracted locally): Table 1 (new
technologies), Table 2 (product information), Table 7 (processors), Table 10
(memory matrix), Table 28 (ASHRAE A2 and its altitude slope), Table 32 (the
processor thermal restriction matrix), Table 33 (the GPU thermal restriction
matrix) with its two notes, and "Thermal air restrictions".

Table 33 is the core. Its columns are ASHRAE A2 (max 35 °C) and three
"Ambient Limit" columns (max 30, 25 and 20 °C). The 400 W A100 40 GB row
says Supported in all four. The 500 W A100 80 GB row says Not supported at A2
and, in the 30 °C column, "Not supported (Max ambient support limit = 28 °C)",
then Supported at 25 and 20. "Thermal air restrictions" says the same in
words: the 80 GB GPU "is not supported within ASHRAE A2. Maximum Ambient
temperature supported is 28 °C".

The columns go onto ``twinkit.restrictions.Matrix`` as four classes. Only
A2's altitude slope is printed (1 °C per 300 m above 900 m, Table 28); the
twin gives the three ambient-limit columns the same slope, which is its
assumption and is labelled wherever it binds.

Table 32, the processor matrix, is flattened in the extraction to a single
"Supported" beside seven rows, and Table 34 says the 2U HPR (Silver) heat sink
"Supports all TDP". The twin reads that as: no processor Dell offers sets the
room. Processors enter the twin as watts and cores (Table 7), not as cells.

Pure: imports only ``typing`` and ``twinkit.restrictions`` (itself pure).
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import NOT_SUPPORTED, STD, Cell, EnvClass, Matrix

TECH_GUIDE_URL = "https://i.dell.com/sites/csdocuments/product_docs/en/poweredge-xe8545-technical-guide.pdf"
STH_URL = "https://www.servethehome.com/dell-emc-poweredge-xe8545-review-amd-epyc-and-nvidia-redstone-server/"
STH_GPU_URL = "https://www.servethehome.com/dell-emc-poweredge-xe8545-review-amd-epyc-and-nvidia-redstone-server/3/"
STH_POWER_URL = "https://www.servethehome.com/dell-emc-poweredge-xe8545-review-amd-epyc-and-nvidia-redstone-server/5/"
ANNOUNCE_URL = "https://www.storagereview.com/news/dell-emc-poweredge-xe8545-with-amd-epyc-7003-announced"
A100_URL = "https://www.nvidia.com/en-us/data-center/a100/"

TG = "Technical Guide Rev. A02"
T1 = f"{TG}, Table 1"
T2 = f"{TG}, Table 2"
T7 = f"{TG}, Table 7"
T10 = f"{TG}, Table 10"
T28 = f"{TG}, Table 28"
T32 = f"{TG}, Table 32"
T33 = f"{TG}, Table 33"
T33_NOTES = f"{TG}, Table 33 notes"
T34 = f"{TG}, Table 34"
AIR = f"{TG}, Thermal air restrictions"
ENV_LIMITS = f"{TG}, Table 29"
STH = "ServeTheHome review, 2021-08-20"
STH_GPU = "ServeTheHome review, page 3"
STH_POWER = "ServeTheHome review, pages 1 and 5"
ANNOUNCE = "StorageReview, 2021-03-15"
NVIDIA = "NVIDIA A100 product page"
ESTIMATE = "the twin's estimate"

# --- The GPU modules: Table 1 and Table 33 ---------------------------------------


class Gpu(NamedTuple):
    id: str
    label: str
    memory_gb: int       # per module (Table 1)
    watts: int           # per module TDP (Table 1, Table 33)
    cells: tuple[str, str, str, str]   # Table 33, columns A2, max 30, max 25, max 20
    source: str


#: Table 33's rows. A cell is "std" (Supported), "not-supported", or "max:<°C>"
#: for "Not supported (Max ambient support limit = 28 °C)" in the 30 °C column.
GPUS = (
    Gpu("40", "NVIDIA A100 40 GB, 400 W", 40, 400, (STD, STD, STD, STD), T33),
    Gpu("80", "NVIDIA A100 80 GB, 500 W", 80, 500, (NOT_SUPPORTED, "max:28", STD, STD), T33),
)
GPU_BY_ID = {g.id: g for g in GPUS}
GPU_COUNT = 4                   # "4x NVIDIA A100 SXM4 w/ NVLINK" (T1)
NVLINK_GBS_PER_GPU = 600        # "NVLink: 600 GB/s", A100 SXM (NVIDIA)
GPU_PCIE_GEN = 4                # "a direct PCIe Gen4 link to CPUs (two to each CPU.)" (STH page 3)
GPUS_PER_CPU = 2                # the same sentence

# --- iDRAC's warning threshold: Table 33 notes ---------------------------------
#: "When the 80 GB GPUs are installed, the iDRAC sets the thermal warning
#: threshold to 28 °C instead of the normal 38 °C."
WARN_NORMAL_C = 38
WARN_EIGHTY_C = 28
#: "If System Board Inlet Temp reaches 28 °C - 32 °C, a warning message is
#: logged. It is possible the GPUs may lower power consumption to avoid
#: thermal damage." Dell writes this in the note about the 80 GB GPUs.
MAY_LOWER_FROM_C = 28

# --- The processors: Table 7 ------------------------------------------------------


class Cpu(NamedTuple):
    id: str
    cores: int
    watts: int
    base_ghz: str
    source: str


CPUS = (
    Cpu("7763", 64, 280, "2.5-2.6", T7),
    Cpu("7713", 64, 225, "2.0", T7),
    Cpu("7663", 56, 225, "2.05-2.15", T7),
    Cpu("7643", 48, 225, "2.2-2.3", T7),
    Cpu("75F3", 32, 280, "3.2-3.3", T7),
    Cpu("7543", 32, 225, "2.7-2.8", T7),
    Cpu("7513", 32, 200, "2.6", T7),
    Cpu("74F3", 24, 240, "3.15-3.25", T7),
    Cpu("7413", 24, 180, "2.55-2.65", T7),
)
CPU_BY_ID = {c.id: c for c in CPUS}
CPU_COUNT = 2                   # "Two AMD Milan (SP3) Processors" (T2)
CPU_MAX_W = 280                 # "Max TDP: 280 W" (T1); "CPU TDP > 280 W are not supported" (AIR)

# --- Memory, power, the room ------------------------------------------------------
DIMM_SLOTS = 32                 # "32x RDIMM DDR4 with ECC" (T2)
DIMM_MAX_GB = 64                # Table 10: 32 GB and 64 GB RDIMMs
MTS_1DPC = 3200                 # Table 10
MTS_2DPC = 2933                 # Table 10
PSU_COUNT = 4                   # "4 x 2400 W (Platinum)" (T2)
PSU_WATTS = 2400
PCIE_CARD_A2_MAX_W = 25         # "PCIe card TDP > 25 W is not supported" (AIR, ASHRAE A2)
A2_MAX_C = 35                   # Table 28: 10-35 °C at or below 900 m
A2_MIN_C = 10
DERATE_ABOVE_M = 900            # Table 28
DERATE_M_PER_C = 300            # Table 28: 1 °C per 300 m above 900 m
MAX_ALTITUDE_M = 3048           # Table 29: maximum operational altitude
#: Everything that is not a GPU or a processor (memory, drives, fans, NICs,
#: the board, conversion loss) at full load. An estimate, picked so that the
#: 400 W build with two 7763s lands above ServeTheHome's "over 2.5kW".
REST_OF_SYSTEM_W = 450
STH_MEASURED_W = 2500           # "can pull over 2.5kW under load" (STH page 5)

NUMBER_SOURCES = {
    "GPU_COUNT": T1, "NVLINK_GBS_PER_GPU": NVIDIA, "GPU_PCIE_GEN": STH_GPU, "GPUS_PER_CPU": STH_GPU,
    "WARN_NORMAL_C": T33_NOTES, "WARN_EIGHTY_C": T33_NOTES, "MAY_LOWER_FROM_C": T33_NOTES,
    "CPU_COUNT": T2, "CPU_MAX_W": T1, "DIMM_SLOTS": T2, "DIMM_MAX_GB": T10,
    "MTS_1DPC": T10, "MTS_2DPC": T10, "PSU_COUNT": T2, "PSU_WATTS": T2,
    "PCIE_CARD_A2_MAX_W": AIR, "A2_MAX_C": T28, "A2_MIN_C": T28, "DERATE_ABOVE_M": T28,
    "DERATE_M_PER_C": T28, "MAX_ALTITUDE_M": ENV_LIMITS, "REST_OF_SYSTEM_W": ESTIMATE,
    "STH_MEASURED_W": STH_POWER,
}

# --- The Matrix -------------------------------------------------------------------

_SLOPE_ASSUMED = "slope not printed; the twin uses A2's 1 °C per 300 m"
CLASSES = (
    EnvClass("A2", A2_MIN_C, A2_MAX_C, DERATE_ABOVE_M, DERATE_M_PER_C, T28),
    EnvClass("max-30", A2_MIN_C, 30, DERATE_ABOVE_M, DERATE_M_PER_C, f"{T33}, 30 °C column ({_SLOPE_ASSUMED})"),
    EnvClass("max-25", A2_MIN_C, 25, DERATE_ABOVE_M, DERATE_M_PER_C, f"{T33}, 25 °C column ({_SLOPE_ASSUMED})"),
    EnvClass("max-20", A2_MIN_C, 20, DERATE_ABOVE_M, DERATE_M_PER_C, f"{T33}, 20 °C column ({_SLOPE_ASSUMED})"),
)
CLASS_IDS = tuple(c.id for c in CLASSES)


def _note(verdict: str) -> str:
    if verdict == NOT_SUPPORTED:
        return "Not supported"
    if verdict.startswith("max:"):
        return f"Not supported (Max ambient support limit = {verdict[4:]} °C)"
    return "Supported"


def _matrix() -> Matrix:
    parts = {
        f"gpu-{g.id}": {cls: Cell(v, _note(v), g.source) for cls, v in zip(CLASS_IDS, g.cells)}
        for g in GPUS
    }
    return Matrix(
        product="PowerEdge XE8545",
        source="Technical Guide Rev. A02, December 2021, Tables 28 and 33",
        classes=CLASSES, parts=parts, ceilings={},
    )


RESTRICTIONS = _matrix()

# --- A build ------------------------------------------------------------------------


class Build(NamedTuple):
    gpu: str = "40"
    cpu: str = "7763"
    inlet_c: int = 25
    altitude_m: int = 0


def check(build: Build) -> Build:
    if build.gpu not in GPU_BY_ID:
        raise KeyError(f"gpu {build.gpu}")
    if build.cpu not in CPU_BY_ID:
        raise KeyError(f"cpu {build.cpu}")
    if not A2_MIN_C <= build.inlet_c <= 45:
        raise ValueError(f"inlet_c {build.inlet_c} outside 10 to 45")
    if not 0 <= build.altitude_m <= MAX_ALTITUDE_M:
        raise ValueError(f"altitude_m {build.altitude_m} outside 0 to {MAX_ALTITUDE_M}")
    return build


def parts_of(build: Build) -> list[str]:
    """The build's Table 33 part: the GPU module. (Processors set no cell.)"""
    return [f"gpu-{check(build).gpu}"]
