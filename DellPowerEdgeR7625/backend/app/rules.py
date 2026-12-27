"""Dell's rules for the PowerEdge R7625, transcribed as data, and the pure
``verdict()`` that reads them.

The R7625 is a 2U, two-socket AMD EPYC 9004 server that Dell sells starting
with one socket filled. Every slot, memory channel and accelerator position
is wired to one processor, so an empty socket takes them with it. Each rule
carries the table or section it came from, its URL and whether this twin's
author read it (``verified``):

* **Dell US product page** (``PRODUCT_URL``, read 2026-12-10): the eighteen
  processors and TDPs, the default build ("3.5" Chassis with up to 12
  SAS3/SATA Drives, 1CPU, LP Adapter PERC 11", "Riser Config 9, 2 x8 FH + 1
  x16 LP", 64 GB RDIMM, a single 800 W supply), the chassis list, the RDIMM
  sizes. No GPU is offered on the page.
* **Installation and Service Manual**, dell.com support pages read
  2026-12-10: expansion card riser Table 1 (which processor each slot is
  wired to) and Table 2 (sixteen riser configurations, processors, rear
  storage, slots per processor), Tables 4 to 20 (the GPU rows and their
  maximum count per configuration), the thermal air restrictions (ASHRAE A3
  and A4 lists) and memory specifications (24 sockets, 4800 MT/s, 3 TB with
  one processor and 6 TB with two).
* **Technical Guide, Rev. A07** (``GUIDE_URL``): refused this twin's reader
  (HTTP 403). DCI-122 quotes "GPU is not supported on 12x3.5-inch
  configurations and system configurations with rear module installed" and
  "Up to 12 channels with 1 DPC per CPU"; the first is applied and shown as
  "reading", the second agrees with the manual's 24 sockets and its 3 TB /
  6 TB maximums.

Pure: no I/O, no clock, no randomness (AST-checked in ``tests/test_rules.py``).
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import Cell, EnvClass, Matrix, build_verdict

PRODUCT_URL = "https://www.dell.com/en-us/shop/ipovw/poweredge-r7625"
ISM_RISER_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7625/per7625_ism_pub/expansion-card-installation-guidelines?guid=guid-cf7b2772-886e-4748-b563-04c143b91a71&lang=en-us"
ISM_AIR_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7625/per7625_ism_pub/thermal-air-restrictions?guid=guid-ba98f589-0db9-4b22-82b9-f6249c73d328&lang=en-us"
ISM_MEMORY_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7625/per7625_ism_pub/memory-specifications?guid=guid-0cc590c9-522e-407f-a4f4-1a2ae8c04399&lang=en-us"
ISM_ENV_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r7625/per7625_ism_pub/environmental-specifications?guid=guid-0646bcfd-195d-46a0-8164-5013cb2cddf0&lang=en-us"
GUIDE_URL = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r7625-technical-guide.pdf"


class Cpu(NamedTuple):
    model: str
    cores: int
    tdp_watts: int


#: Every processor the US product page listed on 2026-12-10, in its order.
CPUS: tuple[Cpu, ...] = (
    Cpu("9124", 16, 200), Cpu("9174F", 16, 320), Cpu("9184X", 16, 320), Cpu("9224", 24, 200),
    Cpu("9274F", 24, 320), Cpu("9334", 32, 210), Cpu("9354", 32, 280), Cpu("9374F", 32, 320),
    Cpu("9384X", 32, 320), Cpu("9454", 48, 290), Cpu("9474F", 48, 360), Cpu("9534", 64, 280),
    Cpu("9554", 64, 360), Cpu("9634", 84, 290), Cpu("9654", 96, 360), Cpu("9684X", 96, 400),
    Cpu("9734", 112, 340), Cpu("9754", 128, 360),
)
CPU_BY_MODEL = {c.model: c for c in CPUS}


class Chassis(NamedTuple):
    id: str
    label: str


#: The product page's front-storage chassis choices.
CHASSIS: tuple[Chassis, ...] = (
    Chassis("8x25", "8 x 2.5-inch"),
    Chassis("8x35", "8 x 3.5-inch"),
    Chassis("12x35", "12 x 3.5-inch"),
    Chassis("16x25", "16 x 2.5-inch"),
    Chassis("24x25", "24 x 2.5-inch"),
    Chassis("edsff", "EDSFF"),
)
CHASSIS_BY_ID = {c.id: c for c in CHASSIS}


class RiserConfig(NamedTuple):
    """One row of manual Table 2, with its GPU table's maximums."""

    number: int
    risers: str
    cpus: int              # "# of CPUs"
    rear_storage: bool     # "Rear Storage Possible"
    x8_cpu1: int
    x16_cpu1: int
    x8_cpu2: int
    x16_cpu2: int
    a2_max: int            # "NVIDIA (GPU A2, FH)" maximum in the config's table
    dw_max: int            # "NVIDIA (GPU A40, FH)" and its siblings' maximum
    table: str             # the config's card table

    @property
    def slots_cpu1(self) -> int:
        return self.x8_cpu1 + self.x16_cpu1

    @property
    def slots_cpu2(self) -> int:
        return self.x8_cpu2 + self.x16_cpu2

    @property
    def lanes_cpu1(self) -> int:
        return 8 * self.x8_cpu1 + 16 * self.x16_cpu1

    @property
    def lanes_cpu2(self) -> int:
        return 8 * self.x8_cpu2 + 16 * self.x16_cpu2


#: Manual Table 2, Config 0 to 15. Configs 4 and 5 come in half-length (HL)
#: and full-length (FL) forms with separate card tables; the double-wide
#: maximum is the FL table's (Table 8: 2; Table 10: 1), the A2 maximum is 4 in
#: both forms.
RISER_CONFIGS: tuple[RiserConfig, ...] = (
    RiserConfig(0, "No riser", 2, False, 0, 0, 0, 0, 0, 0, "Table 3"),
    RiserConfig(1, "R1B + R4B", 2, False, 2, 0, 2, 0, 4, 0, "Table 4"),
    RiserConfig(2, "R1B + R2A + R3B + R4B", 2, False, 2, 1, 4, 1, 6, 0, "Table 5"),
    RiserConfig(3, "R1Q + R2A + R3B + R4Q", 2, False, 2, 1, 4, 1, 6, 0, "Table 6"),
    RiserConfig(4, "R1P + R2A + R3B + R4P", 2, False, 0, 2, 2, 2, 4, 2, "Tables 7 and 8"),
    RiserConfig(5, "R1S + R2A + R3A + R4P", 2, False, 0, 3, 0, 3, 4, 1, "Tables 9 and 10"),
    RiserConfig(6, "R2A + R4Q", 2, True, 0, 1, 2, 1, 2, 0, "Table 11"),
    RiserConfig(7, "R1Q + R2A + R4Q", 2, True, 2, 1, 2, 1, 4, 0, "Table 12"),
    RiserConfig(8, "U.2 R1 paddle + R2A + R3B + R4D paddle", 2, False, 0, 2, 2, 2, 2, 0, "Table 13"),
    RiserConfig(9, "R1B + R2A", 1, False, 2, 1, 0, 0, 2, 0, "Table 14"),
    RiserConfig(10, "R2A + R3B", 2, True, 0, 1, 2, 1, 2, 0, "Table 15"),
    RiserConfig(11, "R1-E3 paddle + R2A + R3B + 2U R4-E3 paddle", 2, True, 0, 2, 2, 2, 2, 0, "Table 16"),
    RiserConfig(12, "R1-E3X4 paddle + R2A + R3B + R4-E3 paddle", 2, False, 0, 2, 2, 2, 2, 0, "Table 17"),
    RiserConfig(13, "R1-E3 paddle + R2A + R3B + R4-SCMX4 paddle", 2, False, 0, 2, 2, 2, 2, 0, "Table 18"),
    RiserConfig(14, "R2A + R3A + R1_R4 paddle", 2, False, 0, 1, 0, 2, 1, 0, "Table 19"),
    RiserConfig(15, "R2A + R3A + E3 R1_R4 paddle", 2, False, 0, 1, 0, 2, 1, 0, "Table 20"),
)
RISER_BY_NUMBER = {r.number: r for r in RISER_CONFIGS}

#: Manual Table 1: each riser position, and the processor its slots are
#: wired to. Riser 2 (R2A) carries slot 3 on processor 1 and slot 6 on 2.
RISER_CPU = {"riser1": (1,), "riser2": (1, 2), "riser3": (2,), "riser4": (2,)}

GPUS = ("none", "a2", "dw")
GPU_LABEL = {
    "none": "No GPU",
    "a2": "NVIDIA A2 (FH)",
    "dw": "Double-wide FH GPU (A40, A100, A800, A30, A16 or MI210 rows)",
}
DIMM_SIZES_GB = (16, 32, 64)
CLASS_IDS = ("A2", "A3", "A4")
SOCKETS = (1, 2)
PSU_COUNTS = (1, 2)

# --- Memory (manual memory specifications; the guide as quoted) ------------
DIMM_SOCKETS = 24            # Table 2: "24, 288-pin"
CHANNELS_PER_CPU = 12        # 24 sockets, one DIMM per channel, two processors
MEMORY_MT_S = 4800           # Table 2: "4800 MT/s"
BYTES_PER_TRANSFER = 8       # a 64-bit DDR5 channel
MAX_TB = {1: 3, 2: 6}        # Table 1: 3 TB single processor, 6 TB dual
#: A3/A4 list: "CPU TDP greater than 200W are not supported."
HOT_ROOM_CPU_MAX_W = 200
#: A3/A4 list: "DIMMs greater than 32 GB are not supported."
HOT_ROOM_DIMM_MAX_GB = 32
#: The guide as quoted: "up to 128 lanes with PCI Express 5 on Dell platforms".
DELL_LANES = 128


class Rule(NamedTuple):
    id: str
    source: str
    quote: str
    url: str
    verified: bool


_ISM = "Installation and Service Manual"
RULES: dict[str, Rule] = {r.id: r for r in (
    Rule("store-default", "Dell US product page, default build",
         "3.5\" Chassis with up to 12 SAS3/SATA Drives, 1CPU, LP Adapter PERC 11; Riser Config 9, 2 x8 FH + 1 x16 LP",
         PRODUCT_URL, True),
    Rule("riser-cpus", f"{_ISM}, expansion card risers, Table 2", "# of CPUs (Config 9: 1; every other config: 2)",
         ISM_RISER_URL, True),
    Rule("riser-wiring", f"{_ISM}, expansion card risers, Table 1",
         "Riser 1B: Slot 1, Slot 2 — Processor 1; Riser 2A: Slot 3 (Processor 1), Slot 6 (Processor 2); "
         "Riser 3B and 4B: Processor 2", ISM_RISER_URL, True),
    Rule("riser-rear", f"{_ISM}, expansion card risers, Table 2",
         "Rear Storage Possible: Yes for Configs 6, 7, 10 and 11", ISM_RISER_URL, True),
    Rule("gpu-per-config", f"{_ISM}, expansion card risers, Tables 4 to 20",
         "NVIDIA (GPU A2, FH) and NVIDIA (GPU A40, FH) rows: slot priority and maximum per configuration",
         ISM_RISER_URL, True),
    Rule("gpu-12x35", "Technical Guide Rev. A07 (as quoted by DCI-122)",
         "GPU is not supported on 12x3.5-inch configurations and system configurations with rear module installed.",
         GUIDE_URL, False),
    Rule("memory", f"{_ISM}, memory specifications, Tables 1 and 2",
         "Memory module sockets: 24, 288-pin; Speed: 4800 MT/s; 3 TB single processor, 6 TB dual processor",
         ISM_MEMORY_URL, True),
    Rule("hot-cpu", f"{_ISM}, thermal air restrictions, ASHRAE A3 and A4",
         "CPU TDP greater than 200W are not supported.", ISM_AIR_URL, True),
    Rule("hot-gpu", f"{_ISM}, thermal air restrictions, ASHRAE A3 and A4",
         "Both SW and DW GPGPU/FPGA are not supported.", ISM_AIR_URL, True),
    Rule("hot-dimm", f"{_ISM}, thermal air restrictions, ASHRAE A3 and A4",
         "DIMMs greater than 32 GB are not supported.", ISM_AIR_URL, True),
    Rule("hot-rear", f"{_ISM}, thermal air restrictions, ASHRAE A3 and A4",
         "Rear drives are not supported.", ISM_AIR_URL, True),
    Rule("hot-psu", f"{_ISM}, thermal air restrictions, ASHRAE A3 and A4",
         "Two PSUs are required in redundant mode, however single PSU failure is not supported.",
         ISM_AIR_URL, True),
    Rule("classes", f"{_ISM}, environmental specifications, Tables 1 to 3",
         "A2 10–35°C, A3 5–40°C, A4 5–45°C; reduced by 1°C/300 m, 175 m and 125 m above 900 m",
         ISM_ENV_URL, True),
)}


def _hot(rule: str) -> dict[str, Cell]:
    no = Cell("not-supported", RULES[rule].quote, RULES[rule].source)
    return {"A2": Cell("std", "no A2 rule", RULES["classes"].source), "A3": no, "A4": no}


#: The A3/A4 lists as a shared-type matrix: a part that is fine at A2 and
#: refused in the two warm classes. The list is the same for A3 and A4 in
#: every line the twin applies (A4 adds "BOSS N1 is not supported", and the
#: twin's build has no BOSS choice).
ROOM_MATRIX = Matrix(
    product="PowerEdge R7625",
    source=f"{_ISM}, thermal air restrictions (dell.com, read 2026-12-10)",
    classes=(
        EnvClass("A2", 10, 35, 900, 300, f"{_ISM}, Table 1"),
        EnvClass("A3", 5, 40, 900, 175, f"{_ISM}, Table 2"),
        EnvClass("A4", 5, 45, 900, 125, f"{_ISM}, Table 3"),
    ),
    parts={"cpu-over-200": _hot("hot-cpu"), "gpu": _hot("hot-gpu"), "dimm-over-32": _hot("hot-dimm"),
           "rear": _hot("hot-rear"), "psu-1": _hot("hot-psu")},
    ceilings={},
)
_ROOM_WORDS = {"cpu-over-200": "hot-cpu", "gpu": "hot-gpu", "dimm-over-32": "hot-dimm",
               "rear": "hot-rear", "psu-1": "hot-psu"}


class Build(NamedTuple):
    sockets: int
    cpu: str
    chassis: str
    riser: int
    rear: bool
    gpu: str
    gpu_count: int
    dimm_gb: int
    psus: int
    ashrae: str


DEFAULT_BUILD = Build(1, "9124", "12x35", 9, False, "none", 0, 64, 1, "A2")


def check(b: Build) -> Build:
    """``KeyError`` for anything the tables do not name."""
    CPU_BY_MODEL[b.cpu], CHASSIS_BY_ID[b.chassis], RISER_BY_NUMBER[b.riser]
    for value, allowed in ((b.sockets, SOCKETS), (b.gpu, GPUS), (b.dimm_gb, DIMM_SIZES_GB),
                           (b.psus, PSU_COUNTS), (b.ashrae, CLASS_IDS)):
        if value not in allowed:
            raise KeyError(value)
    if not 0 <= b.gpu_count <= 6 or (b.gpu == "none") != (b.gpu_count == 0):
        raise KeyError(b.gpu_count)
    return b


class Finding(NamedTuple):
    rule: str
    verdict: str   # "allows" | "blocks" | "note"
    text: str


def room_parts(b: Build) -> list[str]:
    parts = []
    if CPU_BY_MODEL[b.cpu].tdp_watts > HOT_ROOM_CPU_MAX_W:
        parts.append("cpu-over-200")
    if b.gpu != "none":
        parts.append("gpu")
    if b.dimm_gb > HOT_ROOM_DIMM_MAX_GB:
        parts.append("dimm-over-32")
    if b.rear:
        parts.append("rear")
    if b.psus == 1:
        parts.append("psu-1")
    return parts


def room_blocks(b: Build) -> list[str]:
    """The rule ids that refuse the build in its class."""
    return [_ROOM_WORDS[p] for p in room_parts(b) if build_verdict(ROOM_MATRIX, [p], b.ashrae).refused]


def gpu_max(b: Build, kind: str) -> int:
    """How many GPUs of ``kind`` the build may carry: the config's table
    maximum, zero on 12 x 3.5-inch or with a rear module (the guide, as
    quoted), zero in A3 or A4, zero if the config does not fit the sockets."""
    cfg = RISER_BY_NUMBER[b.riser]
    if kind == "none" or cfg.cpus != b.sockets or b.chassis == "12x35" or b.rear or b.ashrae != "A2":
        return 0
    return cfg.a2_max if kind == "a2" else cfg.dw_max


def verdict(b: Build) -> list[Finding]:
    """Every rule that binds this build, in the configurator's order."""
    cpu, cfg = CPU_BY_MODEL[b.cpu], RISER_BY_NUMBER[b.riser]
    out: list[Finding] = []
    if cfg.cpus != b.sockets:
        out.append(Finding("riser-cpus", "blocks",
                           f"Riser Config {cfg.number} is listed for {cfg.cpus} processor{'s' if cfg.cpus > 1 else ''}, "
                           f"and the build has {b.sockets}."))
    else:
        out.append(Finding("riser-wiring", "allows",
                           f"Config {cfg.number} ({cfg.risers}) wires {cfg.slots_cpu1} slot(s) to processor 1 and "
                           f"{cfg.slots_cpu2} to processor 2: {cfg.lanes_cpu1 + cfg.lanes_cpu2} lanes."))
    if b.rear and not cfg.rear_storage:
        out.append(Finding("riser-rear", "blocks", f"Config {cfg.number} has no room for rear storage."))
    if b.gpu != "none":
        label = GPU_LABEL[b.gpu]
        table_max = cfg.a2_max if b.gpu == "a2" else cfg.dw_max
        if table_max == 0:
            out.append(Finding("gpu-per-config", "blocks", f"{cfg.table} lists no {label} for Config {cfg.number}."))
        elif b.gpu_count > table_max:
            out.append(Finding("gpu-per-config", "blocks",
                               f"{cfg.table} allows at most {table_max} x {label} in Config {cfg.number}; the build has {b.gpu_count}."))
        else:
            out.append(Finding("gpu-per-config", "allows",
                               f"{cfg.table}: up to {table_max} x {label} in Config {cfg.number}."))
        if b.chassis == "12x35":
            out.append(Finding("gpu-12x35", "blocks", "No GPU on the 12 x 3.5-inch chassis."))
        if b.rear:
            out.append(Finding("gpu-12x35", "blocks", "No GPU with a rear module installed."))
    for rule in room_blocks(b):
        what = {"hot-cpu": f"the {cpu.tdp_watts} W EPYC {cpu.model}", "hot-gpu": "the GPU",
                "hot-dimm": f"{b.dimm_gb} GB DIMMs", "hot-rear": "rear drives", "hot-psu": "a single supply"}[rule]
        out.append(Finding(rule, "blocks", f"{b.ashrae} does not support {what}."))
    if b.sockets == 1:
        out.append(Finding("memory", "note", "One processor: 12 of the 24 DIMM sockets are usable."))
    return out


def blocked(b: Build) -> bool:
    return any(f.verdict == "blocks" for f in verdict(b))


def dimm_slots_usable(b: Build) -> int:
    return CHANNELS_PER_CPU * b.sockets


def memory_bandwidth_gbps(b: Build) -> float:
    """Usable channels x 4800 MT/s x 8 bytes, in GB/s."""
    return round(dimm_slots_usable(b) * MEMORY_MT_S * BYTES_PER_TRANSFER / 1000, 1)


def configs_selectable(sockets: int) -> list[int]:
    return [r.number for r in RISER_CONFIGS if r.cpus == sockets]


def processors_allowed(ashrae: str) -> list[str]:
    """Store processors the class allows: all at A2, 200 W or less above."""
    if ashrae == "A2":
        return [c.model for c in CPUS]
    return [c.model for c in CPUS if c.tdp_watts <= HOT_ROOM_CPU_MAX_W]


def wired(b: Build) -> tuple[int, int, int, int]:
    """(slots on CPU 1, slots on CPU 2, lanes on CPU 1, lanes on CPU 2) that
    actually reach a processor: a slot wired to an empty socket counts zero."""
    cfg = RISER_BY_NUMBER[b.riser]
    two = b.sockets == 2
    return (cfg.slots_cpu1, cfg.slots_cpu2 if two else 0, cfg.lanes_cpu1, cfg.lanes_cpu2 if two else 0)
