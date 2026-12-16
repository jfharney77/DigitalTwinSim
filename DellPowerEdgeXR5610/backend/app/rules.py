"""The PowerEdge XR5610's thermal-restriction tables, one matrix per chassis.

Dell sells the XR5610 in two chassis that cannot be converted into each
other: **front accessed** (cables, supplies and service at the front) and
**rear accessed**. Dell's thermal restriction matrix gives the two different
ceilings for the same parts. This module holds both as
``twinkit.restrictions.Matrix`` (DCI-110) and answers the twin's three
questions:

* ``ceiling(build, chassis)``: the highest ambient the build may run in, and
  every part that hits that line;
* ``site_ceiling(build, chassis, altitude_m)``: the same at altitude;
* ``orientation_cost(build)``: front ceiling minus rear ceiling.

Pure: imports only ``typing`` and ``twinkit.restrictions`` (itself pure), so
the engine that calls it passes the AST purity check.

**Source of every cell.** Dell, PowerEdge XR5610 Installation and Service
Manual, "Thermal restriction matrix" web page, read on 2026-12-10 through a
summarising fetch (not copied cell by cell): Table 1 (processors, front
accessed), Table 2 (memory, front), Table 3 (commodities, front), Table 4
(processors, rear accessed), Table 5 (memory, rear), Table 6 (commodities,
rear). The spec cited Tables 37 to 42 of the Technical Guide, Rev. A02; that
PDF returned HTTP 403 and was not read. Verdicts are ``heatsink:STD`` or
``heatsink:HPR`` (the heat sink Dell names), ``std`` (supported), or
``not-supported``. A part with no row in a chassis's tables is not listed
there, and the shared type refuses a build that contains it.

**Classes.** Edge1 (50 °C) and Edge2 (55 °C) and the −5 to 55 °C operating
range are on the same manual page. The altitude slope for the Edge classes,
1 °C per 80 m above 900 m, is the spec's reading of the Technical Guide,
which could not be re-read here. The A2 to A4 ranges and slopes (300, 175
and 125 m per °C above 900 m) are the ASHRAE class definitions, not read
from any XR5610 document; each class row says so in its ``table``.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import Cell, EnvClass, Matrix, build_ceiling

MANUAL = "XR5610 Installation and Service Manual, Thermal restriction matrix (web, read 2026-12-10)"
T_CPU_FRONT = "ISM Table 1 (processors, front accessed)"
T_MEM_FRONT = "ISM Table 2 (memory, front accessed)"
T_COM_FRONT = "ISM Table 3 (commodities, front accessed)"
T_CPU_REAR = "ISM Table 4 (processors, rear accessed)"
T_MEM_REAR = "ISM Table 5 (memory, rear accessed)"
T_COM_REAR = "ISM Table 6 (commodities, rear accessed)"
T_ASHRAE = "ASHRAE class definition (estimate: not read from an XR5610 document)"
T_EDGE = "ISM thermal restriction page (range); Technical Guide Rev. A02 via the spec (1 °C/80 m above 900 m, not re-read)"

CLASS_IDS = ("A2", "A3", "A4", "Edge1", "Edge2")

CLASSES = (
    EnvClass("A2", 10, 35, 900, 300, T_ASHRAE),
    EnvClass("A3", 5, 40, 900, 175, T_ASHRAE),
    EnvClass("A4", 5, 45, 900, 125, T_ASHRAE),
    EnvClass("Edge1", -5, 50, 900, 80, T_EDGE),
    EnvClass("Edge2", -5, 55, 900, 80, T_EDGE),
)

STD = "std"
NS = "not-supported"
HS_STD = "heatsink:STD"
HS_HPR = "heatsink:HPR"


class Part(NamedTuple):
    id: str
    name: str
    kind: str        # "cpu" | "memory" | "gpu" | "drive" | "boot" | "optics" | "ocp" | "psu"
    watts: int       # 0 where Dell's matrix gives none
    note: str = ""


def _row(table: str, verdicts: tuple[str, ...], note: str = "") -> dict[str, Cell]:
    assert len(verdicts) == len(CLASS_IDS)
    return {c: Cell(v, note, table) for c, v in zip(CLASS_IDS, verdicts)}


def _upto(table: str, top: str, note: str = "") -> dict[str, Cell]:
    """Supported at every class up to and including ``top``, refused above."""
    i = CLASS_IDS.index(top)
    return _row(table, tuple(STD if k <= i else NS for k in range(len(CLASS_IDS))), note)


def _hs(table: str, spec: str, note: str = "") -> dict[str, Cell]:
    """A processor row: five letters, S (STD), H (HPR) or - (not supported)."""
    code = {"S": HS_STD, "H": HS_HPR, "-": NS}
    return _row(table, tuple(code[ch] for ch in spec), note)


#: Every processor in Dell's Tables 1 and 4, with its TDP from those tables.
#: Dell's two tables disagree on two brand names (5423N and 3408U are "Gold"
#: in Table 1 and "Bronze" in Table 4); the twin keeps the model number and
#: shows both names rather than picking one.
CPUS: dict[str, Part] = {
    p.id: p for p in (
        Part("4514Y", "Xeon Silver 4514Y", "cpu", 150, "5th Generation part; see the open question"),
        Part("6433N", "Xeon Gold 6433N", "cpu", 205),
        Part("6423N", "Xeon Gold 6423N", "cpu", 195),
        Part("6403N", "Xeon Gold 6403N", "cpu", 185),
        Part("4510", "Xeon Silver 4510", "cpu", 150, "5th Generation part; see the open question"),
        Part("5423N", "Xeon 5423N (Gold in Table 1, Bronze in Table 4)", "cpu", 145),
        Part("4509Y", "Xeon Silver 4509Y", "cpu", 125, "5th Generation part; see the open question"),
        Part("6438N", "Xeon Gold 6438N", "cpu", 205),
        Part("6421N", "Xeon Gold 6421N", "cpu", 185),
        Part("5411N", "Xeon Gold 5411N", "cpu", 165),
        Part("5412U", "Xeon Gold 5412U", "cpu", 185),
        Part("5416S", "Xeon Gold 5416S", "cpu", 150),
        Part("3408U", "Xeon 3408U (Gold in Table 1, Bronze in Table 4)", "cpu", 125),
    )
}

#: Table 1 and Table 4, one five-letter code a processor (A2 A3 A4 Edge1 Edge2).
_CPU_FRONT = {
    "4514Y": "SSSSH", "6433N": "SSSHH", "6423N": "SSSSH", "6403N": "SSSSH",
    "4510": "SSSSS", "5423N": "SSSSS", "4509Y": "SSSSS", "6438N": "SSSSH",
    "6421N": "SSSSS", "5411N": "SSSSS", "5412U": "SSSSH", "5416S": "SSSSS",
    "3408U": "SSSSS",
}
_CPU_REAR = {
    "4514Y": "SSSH-", "6433N": "SSSSH", "6423N": "SSSSS", "6403N": "SSSSS",
    "4510": "SSSSS", "5423N": "SSSSS", "4509Y": "SSSSS", "6438N": "SSSSS",
    "6421N": "SSSSS", "5412U": "SSSSH", "5411N": "SSSSS", "5416S": "SSSSS",
    "3408U": "SSSSS",
}

PARTS: dict[str, Part] = {
    **CPUS,
    **{p.id: p for p in (
        Part("rdimm-16", "16 GB DDR5 RDIMM", "memory", 0),
        Part("rdimm-32", "32 GB DDR5 RDIMM", "memory", 0),
        Part("rdimm-64", "64 GB DDR5 RDIMM", "memory", 0),
        Part("rdimm-96", "96 GB DDR5 RDIMM (5600 MT/s)", "memory", 0),
        Part("rdimm-128", "128 GB DDR5 RDIMM", "memory", 0),
        Part("nvidia-a2", "NVIDIA A2", "gpu", 0),
        Part("nvidia-l4", "NVIDIA L4", "gpu", 0),
        Part("nvme-25", "2.5-inch NVMe SSD", "drive", 0),
        Part("sas-25", "2.5-inch SAS SSD", "drive", 0),
        Part("boss-n1", "BOSS-N1 (M.2 NVMe)", "boot", 0),
        Part("optics-70", "Optic rated 70 °C", "optics", 0),
        Part("optics-85", "Optic rated 85 °C", "optics", 0),
        Part("ocp", "OCP 3.0 card (Dell qualified)", "ocp", 0),
        Part("psu-single", "One power supply", "psu", 0),
        Part("psu-pair", "Two power supplies, redundant", "psu", 0),
    )},
}

_MEM_NOTE = "16 to 64 GB at every class; 96 and 128 GB at A2 only"
_PSU_NOTE = "Dual PSU in redundant mode is required while ambient > 50 °C"


def _common(cpu_table: str, mem_table: str, com_table: str, cpu_rows: dict[str, str]) -> dict[str, dict[str, Cell]]:
    rows = {cpu: _hs(cpu_table, code, CPUS[cpu].note) for cpu, code in cpu_rows.items()}
    for gb in (16, 32, 64):
        rows[f"rdimm-{gb}"] = _upto(mem_table, "Edge2", _MEM_NOTE)
    for gb in (96, 128):
        rows[f"rdimm-{gb}"] = _upto(mem_table, "A2", _MEM_NOTE)
    rows["nvme-25"] = _upto(com_table, "A2")
    rows["psu-single"] = _upto(com_table, "Edge1", _PSU_NOTE)
    rows["psu-pair"] = _upto(com_table, "Edge2", _PSU_NOTE)
    return rows


FRONT = Matrix(
    product="PowerEdge XR5610, front accessed",
    source=MANUAL,
    classes=CLASSES,
    parts={
        **_common(T_CPU_FRONT, T_MEM_FRONT, T_COM_FRONT, _CPU_FRONT),
        "nvidia-a2": _upto(T_COM_FRONT, "Edge1"),
        "nvidia-l4": _upto(T_COM_FRONT, "Edge1"),
        "sas-25": _upto(T_COM_FRONT, "A4"),
    },
    ceilings={},
)

REAR = Matrix(
    product="PowerEdge XR5610, rear accessed",
    source=MANUAL,
    classes=CLASSES,
    parts={
        **_common(T_CPU_REAR, T_MEM_REAR, T_COM_REAR, _CPU_REAR),
        "nvidia-a2": _upto(T_COM_REAR, "A3"),
        "nvidia-l4": _upto(T_COM_REAR, "A3"),
        "sas-25": _upto(T_COM_REAR, "A4", "the summary read was ambiguous at A3 and A4; taken as the front's 45 °C"),
        "boss-n1": _upto(T_COM_REAR, "A2"),
        "optics-70": _upto(T_COM_REAR, "A2"),
        "optics-85": _upto(T_COM_REAR, "A4"),
        "ocp": _upto(T_COM_REAR, "A2"),
    },
    ceilings={},
)

MATRICES = {"front": FRONT, "rear": REAR}
CHASSIS = ("front", "rear")


class Answer(NamedTuple):
    """The ceiling of one build in one chassis."""

    chassis: str
    limit_c: float | None          # None when the build cannot be ordered
    sea_level_c: float | None
    class_id: str
    binding_parts: tuple[str, ...]  # every part whose own ceiling is the limit
    table: str
    refused_by: tuple[str, ...]     # parts with no row in this chassis's tables


def part_ceiling(part: str, chassis: str, altitude_m: float = 0) -> float | None:
    """One part's own ceiling in one chassis (None: no row, or never supported)."""
    return build_ceiling(MATRICES[chassis], [part], altitude_m).limit_c


def ceiling(build: list[str] | tuple[str, ...], chassis: str, altitude_m: float = 0) -> Answer:
    """The lowest supported ambient over every part in the build, and the
    parts that hit it. Reads the shared ``build_ceiling``; the binding parts
    are every part whose own ceiling equals the build's."""
    matrix = MATRICES[chassis]
    parts = list(build)
    missing = tuple(p for p in parts if p not in matrix.parts and p not in matrix.ceilings)
    got = build_ceiling(matrix, parts, altitude_m)
    if got.refused:
        return Answer(chassis, None, None, "", (got.part,) if got.part else (), got.table, missing)
    binding = tuple(
        p for p in dict.fromkeys(parts)
        if (c := part_ceiling(p, chassis, altitude_m)) is not None and abs(c - got.limit_c) < 1e-9
    )
    return Answer(chassis, round(got.limit_c, 2), got.sea_level_c, got.class_id, binding, got.table, missing)


def site_ceiling(build: list[str] | tuple[str, ...], chassis: str, altitude_m: float) -> float | None:
    """The build's ceiling at a site's altitude: each class derated with its
    own slope above 900 m (Edge classes 1 °C per 80 m)."""
    return ceiling(build, chassis, altitude_m).limit_c


def orientation_cost(build: list[str] | tuple[str, ...], altitude_m: float = 0) -> float | None:
    """Front ceiling minus rear ceiling, in °C; None if either is refused."""
    f = ceiling(build, "front", altitude_m).limit_c
    r = ceiling(build, "rear", altitude_m).limit_c
    if f is None or r is None:
        return None
    return round(f - r, 2)


class Build(NamedTuple):
    id: str
    name: str
    parts: tuple[str, ...]
    why: str


#: The pinned builds. Quantities do not change a ceiling, so a build lists
#: each part once; the counts live in ``name``.
BUILDS: dict[str, Build] = {
    b.id: b for b in (
        Build("telco", "Telco build: Gold 6421N, 4 x 64 GB, 2 x SAS SSD, 1100 W -48 V DC pair",
              ("6421N", "rdimm-64", "sas-25", "psu-pair"),
              "The spec expected 55 °C; the SAS SSD's 45 °C line binds in both chassis."),
        Build("inference", "Inference build: the telco build's processor, memory and supplies plus 2 x NVIDIA L4, no front drives",
              ("6421N", "rdimm-64", "psu-pair", "nvidia-l4"),
              "The L4 binds in both chassis: 50 °C front, 40 °C rear."),
        Build("inference-sas", "Inference build with 2 x SAS SSD",
              ("6421N", "rdimm-64", "sas-25", "psu-pair", "nvidia-l4"),
              "Front: the SAS SSD binds at 45 °C. Rear: the L4 binds at 40 °C."),
        Build("nvme", "NVMe build: the telco build with 2.5-inch NVMe in place of SAS",
              ("6421N", "rdimm-64", "nvme-25", "psu-pair"),
              "The NVMe drive binds at 35 °C in both chassis; orientation costs nothing."),
    )
}

#: The build of the ``psu-fail`` scenario (TI-035): nothing in it stops below
#: Edge2, so the supplies alone decide the ceiling. Kept out of ``BUILDS`` so
#: the default answer does not change. The 6421N takes the standard (STD) heat
#: sink at every class in both chassis (Tables 1 and 4); the BOSS-N1 is left
#: out because the front tables do not list it.
EDGE2 = Build(
    "edge2",
    "Edge2 build: Gold 6421N with the standard (STD) heat sink, 4 x 64 GB, a PSU pair, no drives, no GPU",
    ("6421N", "rdimm-64", "psu-pair"),
    "Nothing else stops below 55 °C, so the supplies decide. No BOSS-N1 boot module: "
    "the front-accessed tables do not list it.",
)
SCENARIO_BUILDS: dict[str, Build] = {EDGE2.id: EDGE2}


def with_one_supply(build: list[str] | tuple[str, ...]) -> tuple[str, ...]:
    """The same parts with one power supply working instead of the pair."""
    return tuple("psu-single" if p == "psu-pair" else p for p in build)


DEFAULT_BUILD = "inference"
DEFAULT_CHASSIS = "front"
ALTITUDE_CASE_M = 1700
