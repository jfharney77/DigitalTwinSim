"""Dell's thermal tables for the PowerEdge R6725, transcribed as data, and the
one pure function that reads them: ``verdict(cpu, chassis, ashrae)``.

Everything in this module is a transcription, not a model. The source is the
*Dell PowerEdge R6725 Installation and Service Manual*, Rev. A06 (November
2025), "Technical specifications":

    Table 37  Thermal restriction matrix (processor x storage configuration)
    Tables 38 to 44  Thermal air restrictions, one per storage configuration
    Tables 27 to 29  ASHRAE A2, A3 and A4 continuous-operation ranges

and Dell's UK configurator for the list of processors on sale. ``sources.json``
and ``VERIFICATION.md`` record how each was read and where the tables
disagree with each other. No cell here is inferred from physics: where the
manual has no row (two store-listed processors) the verdict is ``not-listed``
and the twin says nothing more.

Pure: no I/O, no clock, no randomness (AST-checked in ``tests/test_matrix.py``).
"""

from __future__ import annotations

from typing import NamedTuple

#: Dell's online copy of the manual. The twin cites the manual's front page
#: rather than per-section links: dell.com refused automated reads of the
#: section pages, so their addresses could not be confirmed. The cells were
#: transcribed from the Rev. A06 PDF (``MANUAL_PDF_URL``), page 42 to 46.
MANUAL_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r6725/r6725_ism/about-this-document"
MANUAL_PDF_URL = "https://www.team.ru/manuals/dell/poweredge-r6725-ism.pdf"
STORE_URL = "https://www.dell.com/en-uk/shop/ipovw/poweredge-r6725"

#: Dell's UK configurator, read 2026-12-05: the heat sink it selects by
#: default is "Heatsink for 2 CPU Configuration (CPU less than or equal to
#: 240W)". The same number is the A3 processor limit in five of the manual's
#: seven air tables. The twin quotes it; it does not derive a verdict from it.
STORE_HEATSINK_LINE_WATTS = 240
STORE_HEATSINK_LINE_SOURCE = STORE_URL


class Cpu(NamedTuple):
    model: str
    cores: int
    tdp_watts: int          # the store's figure, and Table 37's "TDP (W)" column
    group: str              # Table 37's "CPU group"; "" when the matrix has no row
    ctdp: str               # Table 37's "cTDP (W)" range; "" when no row


#: Every processor Dell's UK store listed for the R6725 on 2026-12-05, in the
#: store's order of core count. ``group`` and ``ctdp`` are Table 37's.
CPUS: tuple[Cpu, ...] = (
    Cpu("9015", 8, 125, "C", "120-155"),
    Cpu("9115", 16, 125, "C", "120-155"),
    Cpu("9135", 16, 200, "B", "200-240"),
    Cpu("9175F", 16, 320, "E", "320-400"),
    Cpu("9255", 24, 200, "B", "200-240"),
    Cpu("9275F", 24, 320, "E", "320-400"),
    Cpu("9335", 32, 210, "B", "200-240"),
    Cpu("9355", 32, 280, "A", "240-300"),
    Cpu("9375F", 32, 320, "E", "320-400"),
    Cpu("9455", 48, 300, "", ""),      # on the store, no row in Table 37
    Cpu("9475F", 48, 400, "E", "320-400"),
    Cpu("9535", 64, 300, "", ""),      # on the store, no row in Table 37
    Cpu("9555", 64, 360, "E", "320-400"),
    Cpu("9575F", 64, 400, "E", "320-400"),
    Cpu("9655", 96, 400, "E", "320-400"),
    Cpu("9745", 128, 400, "E", "320-400"),
    Cpu("9755", 128, 500, "G", "450-500"),
    Cpu("9825", 144, 390, "E", "320-400"),
    Cpu("9845", 160, 390, "E", "320-400"),
    Cpu("9965", 192, 500, "G", "450-500"),
)
CPU_BY_MODEL = {c.model: c for c in CPUS}


class Chassis(NamedTuple):
    id: str
    label: str              # the manual's name for the storage configuration
    refs: str               # Table 37's "storage configuration reference no."
    drives: int             # drive bays, front plus rear
    # Tables 38 to 44, the A2 column: "Maximum 30 C for CPU > N W", and
    # "CPU > N W is not supported" (None when the table has no such line).
    a2_max30_above: int
    a2_unsupported_above: int | None
    # A3 and A4 columns: "CPU > N W is not supported"; None is "Not supported".
    a3_limit: int | None
    a4_limit: int | None


#: Table 37's eight columns, left to right. The 8 x 2.5-inch chassis has two
#: columns because the manual splits it by configuration reference number; it
#: does not say which build each number names, so the twin does not either.
CHASSIS: tuple[Chassis, ...] = (
    Chassis("8x25-a", "8 x 2.5-inch, configurations C02-02 and C02-03", "C02-02, C02-03", 8, 400, None, 240, 195),
    Chassis("8x25-b", "8 x 2.5-inch, configurations C02-04 and C02-05", "C02-04, C02-05", 8, 300, 400, 240, 195),
    Chassis("8xe3s", "8 x EDSFF E3.S NVMe", "C03-02", 8, 400, None, 240, None),
    Chassis("no-bp", "No backplane", "", 0, 400, None, 240, 195),
    Chassis("16xe3s", "16 x EDSFF E3.S NVMe", "C05-02, C05-03", 16, 400, None, 240, None),
    Chassis("4x35", "4 x 3.5-inch SAS/SATA", "C01", 4, 300, 400, 195, None),
    Chassis("10x25", "10 x 2.5-inch SAS/SATA", "C04-01, C04-02, C04-04, C04-05", 10, 300, 400, 195, None),
    Chassis("20xe3s", "20 x EDSFF E3.S NVMe + 2 rear", "C06", 22, 300, 400, 240, None),
)
CHASSIS_BY_ID = {c.id: c for c in CHASSIS}
CHASSIS_IDS = tuple(c.id for c in CHASSIS)

# One cell of Table 37. S, V and P are the three fan types (Standard, HPR
# Silver, HPR Platinum); a trailing * is the manual's "**" mark, "Components
# that support max 30 C"; D is "Require DLC".
STD, SILVER, PLATINUM = "STD", "HPR Silver", "HPR Platinum"
FAN_TIERS = (STD, SILVER, PLATINUM)
_FAN = {"S": STD, "V": SILVER, "P": PLATINUM}

_ROW_C = "S S S S S V S V"
_ROW_B = "S S S S S V S P"
_ROW_A = "V V V V V V* V P*"
_ROW_E_320 = "P V* P V P D V P"       # 9175F, 9275F
_ROW_E = "P V* P V P D V* P*"         # 9375F and every other group E part
# Group G is printed with nine cells for eight columns and no OPN. The twin
# drops the first cell: that reading, and only that one, agrees with Tables
# 38 to 44 on all eight chassis (tests/test_matrix.py holds it to them).
_ROW_G = "P* D P* P* P* D D D"

#: Table 37 by processor model, cells in ``CHASSIS`` order.
MATRIX: dict[str, tuple[str, ...]] = {
    model: tuple(row.split())
    for model, row in {
        "9015": _ROW_C, "9115": _ROW_C,
        "9335": _ROW_B, "9255": _ROW_B, "9135": _ROW_B,
        "9355": _ROW_A,
        "9175F": _ROW_E_320, "9275F": _ROW_E_320,
        "9375F": _ROW_E, "9475F": _ROW_E, "9555": _ROW_E, "9575F": _ROW_E,
        "9655": _ROW_E, "9745": _ROW_E, "9825": _ROW_E, "9845": _ROW_E,
        "9965": _ROW_G, "9755": _ROW_G,
    }.items()
}


class Ashrae(NamedTuple):
    id: str
    min_c: int
    max_c: int              # Tables 27 to 29, at or below 900 m


ASHRAE: tuple[Ashrae, ...] = (Ashrae("A2", 10, 35), Ashrae("A3", 5, 40), Ashrae("A4", 5, 45))
ASHRAE_BY_ID = {a.id: a for a in ASHRAE}
ASHRAE_IDS = tuple(a.id for a in ASHRAE)
#: Tables 27 to 29: above 900 m the maximum falls 1 C per 300 m.
DERATE_ABOVE_M = 900
DERATE_M_PER_C = 300
#: The "**" mark in Table 37.
RESTRICTED_INLET_C = 30

#: Tables 38 to 44, A3 and A4 columns: what else the class takes away. The
#: wording is the twin's paraphrase of the table rows.
A3_CONDITIONS = (
    "The HPR Silver fan is needed.",
    "RDIMMs of 64 GB or more are not supported.",
    "No GPU.",
    "Two power supplies are required, and performance may be reduced if one fails.",
    "No PCIe card over 25 W, and none that Dell has not qualified.",
    "The OCP card needs 85 °C active optics or a DAC cable.",
)
A4_CONDITIONS = A3_CONDITIONS[:5] + (
    "OCP network cards are not supported.",
    "BOSS-N1 is not supported.",
)

DEFAULT_CPU = "9755"
DEFAULT_CHASSIS = "10x25"
DEFAULT_ASHRAE = "A2"

AIR, AIR_RESTRICTED, DLC_REQUIRED, NOT_SUPPORTED, NOT_LISTED = (
    "air", "air-restricted", "dlc-required", "not-supported", "not-listed",
)


class Verdict(NamedTuple):
    cpu: str
    chassis: str
    ashrae: str
    kind: str               # one of the five constants above
    fan: str                # a FAN_TIERS member, or "" when no fan is named
    max_inlet_c: int | None  # the inlet limit Dell states, None when it states none
    #: What Table 37 says for this processor in this chassis before the class
    #: is applied: "S", "V*", "D", ... or "" when the matrix has no row.
    cell: str

    @property
    def dlc_required(self) -> bool:
        return self.kind == DLC_REQUIRED

    @property
    def refused(self) -> bool:
        """The order cannot be built as picked, on what Dell publishes."""
        return self.kind in (NOT_SUPPORTED, NOT_LISTED)


def cell(cpu: str, chassis: str) -> str:
    """Table 37's cell, or "" when the matrix has no row for the processor."""
    row = MATRIX.get(cpu)
    return row[CHASSIS_IDS.index(chassis)] if row else ""


def stricter_fan(a: str, b: str) -> str:
    return a if FAN_TIERS.index(a) >= FAN_TIERS.index(b) else b


def verdict(cpu: str, chassis: str, ashrae: str) -> Verdict:
    """What Dell's tables say about one order. Raises ``KeyError`` for a
    processor, chassis or class the tables do not name.

    A2 is Table 37 read directly. A3 and A4 are the air tables' processor
    limits; the fan named there is the HPR Silver fan, and where Table 37
    already asks for a stronger one the twin reports the stronger (its
    reading: neither table says how the two combine).
    """
    part, box, klass = CPU_BY_MODEL[cpu], CHASSIS_BY_ID[chassis], ASHRAE_BY_ID[ashrae]
    code = cell(cpu, chassis)
    if not code:
        return Verdict(cpu, chassis, ashrae, NOT_LISTED, "", None, "")
    if klass.id == "A2":
        if code == "D":
            return Verdict(cpu, chassis, ashrae, DLC_REQUIRED, "", None, code)
        fan = _FAN[code[0]]
        if code.endswith("*"):
            return Verdict(cpu, chassis, ashrae, AIR_RESTRICTED, fan, RESTRICTED_INLET_C, code)
        return Verdict(cpu, chassis, ashrae, AIR, fan, klass.max_c, code)
    limit = box.a3_limit if klass.id == "A3" else box.a4_limit
    if limit is None or part.tdp_watts > limit or code == "D":
        return Verdict(cpu, chassis, ashrae, NOT_SUPPORTED, "", None, code)
    return Verdict(cpu, chassis, ashrae, AIR, stricter_fan(_FAN[code[0]], SILVER), klass.max_c, code)


def class_limit(chassis: str, ashrae: str) -> int | None:
    """The air table's processor limit in watts for a class above A2, or
    None where the table reads "Not supported" (and for A2, which has no
    single limit)."""
    box = CHASSIS_BY_ID[chassis]
    return {"A2": None, "A3": box.a3_limit, "A4": box.a4_limit}[ashrae]


def conditions(ashrae: str) -> tuple[str, ...]:
    return {"A2": (), "A3": A3_CONDITIONS, "A4": A4_CONDITIONS}[ashrae]


def all_verdicts(cpu: str) -> list[Verdict]:
    """One processor across every chassis and class: 24 cells."""
    return [verdict(cpu, c, a) for a in ASHRAE_IDS for c in CHASSIS_IDS]
