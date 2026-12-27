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

The tables are held twice, on purpose. ``MATRIX``, ``CHASSIS`` and ``ASHRAE``
are the transcription in the manual's own shape, which the tests compare with
the printed cells. ``RESTRICTIONS`` is the same data as a
``twinkit.restrictions.Matrix`` (one cell per processor, chassis and class,
each naming its table), and ``verdict()`` reads its answer from that through
the shared ``build_verdict``. Nothing about the answers changed when the
second form was added (DCI-110): ``tests/test_matrix.py`` holds every one of
the 480 verdicts to the rule it had before.

Pure: no I/O, no clock, no randomness (AST-checked in ``tests/test_matrix.py``).
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import LIQUID
from twinkit.restrictions import NOT_LISTED as _NOT_LISTED
from twinkit.restrictions import NOT_SUPPORTED as _NOT_SUPPORTED
from twinkit.restrictions import Cell, EnvClass, Matrix, build_verdict

#: Dell's online copy of the manual. The twin cites the manual's front page
#: rather than per-section links: dell.com refused automated reads of the
#: section pages, so their addresses could not be confirmed. The cells were
#: transcribed from the Rev. A06 PDF (``MANUAL_PDF_URL``), page 42 to 46.
MANUAL_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r6725/r6725_ism/about-this-document"
MANUAL_PDF_URL = "https://www.team.ru/manuals/dell/poweredge-r6725-ism.pdf"
STORE_URL = "https://www.dell.com/en-uk/shop/ipovw/poweredge-r6725"
#: dell.com's own pages for Table 37 and Tables 38 to 44, read 2026-12-12 to
#: see whether the two still disagree (they do; VERIFICATION.md). They print
#: no revision number.
DELL_MATRIX_PAGE_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r6725/r6725_ism/thermal-restriction-matrix?guid=guid-4623defd-c6aa-4a26-b28c-4b033e2e40b8&lang=en-us"
DELL_AIR_PAGE_URL = "https://www.dell.com/support/manuals/en-us/oth-xlr6725/r6725_ism/thermal-air-restrictions?guid=guid-3caa7ead-cbcb-4dd4-b44d-17be7b90eb07&lang=en-us"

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
    #: Which of Tables 38 to 44 is this chassis's air table (the manual's
    #: table titles, Rev. A06 pages 43 to 46).
    air_table: str = ""


#: Table 37's eight columns, left to right. The 8 x 2.5-inch chassis has two
#: columns because the manual splits it by configuration reference number; it
#: does not say which build each number names, so the twin does not either.
CHASSIS: tuple[Chassis, ...] = (
    Chassis("8x25-a", "8 x 2.5-inch, configurations C02-02 and C02-03", "C02-02, C02-03", 8, 400, None, 240, 195, "Table 40"),
    Chassis("8x25-b", "8 x 2.5-inch, configurations C02-04 and C02-05", "C02-04, C02-05", 8, 300, 400, 240, 195, "Table 40"),
    Chassis("8xe3s", "8 x EDSFF E3.S NVMe", "C03-02", 8, 400, None, 240, None, "Table 41"),
    Chassis("no-bp", "No backplane", "", 0, 400, None, 240, 195, "Table 38"),
    Chassis("16xe3s", "16 x EDSFF E3.S NVMe", "C05-02, C05-03", 16, 400, None, 240, None, "Table 43"),
    Chassis("4x35", "4 x 3.5-inch SAS/SATA", "C01", 4, 300, 400, 195, None, "Table 39"),
    Chassis("10x25", "10 x 2.5-inch SAS/SATA", "C04-01, C04-02, C04-04, C04-05", 10, 300, 400, 195, None, "Table 42"),
    Chassis("20xe3s", "20 x EDSFF E3.S NVMe + 2 rear", "C06", 22, 300, 400, 240, None, "Table 44"),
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
#: Tables 27 to 29: above 900 m the maximum falls 1 C per 300 m. All three
#: tables print the same line, "Maximum temperature is reduced by 1°C/300 m
#: (1.8°F/984 ft) above 900 m (2953 ft)", re-read for DCI-110 on 2026-12-09
#: from page 39 of the Rev. A06 mirror PDF. ``RESTRICTIONS`` below carries the
#: slope once per class, so a manual that differs by class has somewhere to
#: say so.
DERATE_ABOVE_M = 900
DERATE_M_PER_C = 300
#: The table each class's range and slope were read from.
ASHRAE_TABLES = {"A2": "Table 27", "A3": "Table 28", "A4": "Table 29"}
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


class Reading(NamedTuple):
    """What one of Dell's tables says for a processor in a chassis at A2."""

    table: str              # "Table 37", or the chassis's own air table
    kind: str               # AIR, AIR_RESTRICTED, DLC_REQUIRED or NOT_SUPPORTED
    max_inlet_c: int | None  # None where the table allows no air


class Conflict(NamedTuple):
    """Table 37 and the chassis's air table giving different answers. The
    verdict is Table 37's; ``air`` is the other reading."""

    matrix: Reading
    air: Reading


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
    def conflict(self) -> Conflict | None:
        """Both readings where Dell's two tables disagree, else None. It is
        not a tuple field: it changes nothing about the verdict."""
        return table_conflict(self.cpu, self.chassis, self.ashrae)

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


def air_table_reading(cpu: str, chassis: str) -> Reading:
    """The A2 column of the chassis's own air table (Tables 38 to 44) for one
    processor: not supported above one wattage, capped at 30 C above another,
    else the class's maximum."""
    watts, box = CPU_BY_MODEL[cpu].tdp_watts, CHASSIS_BY_ID[chassis]
    if box.a2_unsupported_above is not None and watts > box.a2_unsupported_above:
        return Reading(box.air_table, NOT_SUPPORTED, None)
    if watts > box.a2_max30_above:
        return Reading(box.air_table, AIR_RESTRICTED, RESTRICTED_INLET_C)
    return Reading(box.air_table, AIR, ASHRAE_BY_ID["A2"].max_c)


def table_conflict(cpu: str, chassis: str, ashrae: str) -> Conflict | None:
    """Where Table 37 and the air table answer differently. Only at A2: above
    it the verdict already comes from the air tables. "Require DLC" beside
    "not supported" on air is agreement, and a processor with no Table 37 row
    has only one reading."""
    code = cell(cpu, chassis)
    if ashrae != "A2" or not code:
        return None
    if code == "D":
        first = Reading("Table 37", DLC_REQUIRED, None)
    elif code.endswith("*"):
        first = Reading("Table 37", AIR_RESTRICTED, RESTRICTED_INLET_C)
    else:
        first = Reading("Table 37", AIR, ASHRAE_BY_ID["A2"].max_c)
    other = air_table_reading(cpu, chassis)
    if (first.kind, first.max_inlet_c) == (other.kind, other.max_inlet_c):
        return None
    if first.kind == DLC_REQUIRED and other.kind == NOT_SUPPORTED:
        return None
    return Conflict(first, other)


def stricter_fan(a: str, b: str) -> str:
    return a if FAN_TIERS.index(a) >= FAN_TIERS.index(b) else b


MANUAL_TITLE = "Dell PowerEdge R6725 Installation and Service Manual, Rev. A06, November 2025"


def _order_part(cpu: str, chassis: str) -> str:
    """The part id of one processor in one chassis in ``RESTRICTIONS``."""
    return f"{cpu}@{chassis}"


def _air_part(chassis: str) -> str:
    """The part id of a chassis's air table: what the class itself asks for."""
    return f"air@{chassis}"


def _restrictions() -> Matrix:
    """Tables 27 to 29 and 37 to 44 as one shared-type matrix.

    Per processor and chassis: at A2 the Table 37 cell (a fan type, or
    liquid); at A3 and A4 the air table's processor limit, so a part over the
    limit is not supported and a part under it keeps Table 37's fan. The air
    table's own "HPR Silver fan is needed" is a second part, ``air@<chassis>``,
    so the shared verdict reports the stronger of the two fans. The "**" mark
    is a 30 C ceiling on the part.
    """
    parts: dict[str, dict[str, Cell]] = {}
    ceilings: dict[str, Cell] = {}
    for box in CHASSIS:
        parts[_air_part(box.id)] = {
            "A2": Cell("std", "", box.air_table),
            "A3": Cell(f"fan:{SILVER}", A3_CONDITIONS[0], box.air_table),
            "A4": Cell(f"fan:{SILVER}", A3_CONDITIONS[0], box.air_table),
        }
    for model, row in MATRIX.items():
        watts = CPU_BY_MODEL[model].tdp_watts
        for box, code in zip(CHASSIS, row):
            fan = Cell("liquid", "Require DLC", "Table 37") if code == "D" else Cell(f"fan:{_FAN[code[0]]}", "", "Table 37")
            cells = {"A2": fan}
            for class_id, limit in (("A3", box.a3_limit), ("A4", box.a4_limit)):
                if limit is None:
                    cells[class_id] = Cell("not-supported", "Not supported", box.air_table)
                elif watts > limit:
                    cells[class_id] = Cell("not-supported", f"CPU > {limit} W is not supported", box.air_table)
                elif code == "D":
                    cells[class_id] = Cell("not-supported", "Require DLC at A2; the air tables do not answer with liquid", "Table 37")
                else:
                    cells[class_id] = fan
            parts[_order_part(model, box.id)] = cells
            if code.endswith("*"):
                ceilings[_order_part(model, box.id)] = Cell(
                    f"max:{RESTRICTED_INLET_C}", "Components that support max 30 C", "Table 37"
                )
    return Matrix(
        product="PowerEdge R6725",
        source=MANUAL_TITLE,
        classes=tuple(
            EnvClass(a.id, a.min_c, a.max_c, DERATE_ABOVE_M, DERATE_M_PER_C, ASHRAE_TABLES[a.id])
            for a in ASHRAE
        ),
        parts=parts,
        ceilings=ceilings,
        fan_tiers=FAN_TIERS,
    )


#: Dell's tables as a ``twinkit.restrictions.Matrix``. Processors the store
#: lists and Table 37 does not have no entry, which the shared verdict reads
#: as not listed.
RESTRICTIONS: Matrix = _restrictions()


def verdict(cpu: str, chassis: str, ashrae: str) -> Verdict:
    """What Dell's tables say about one order. Raises ``KeyError`` for a
    processor, chassis or class the tables do not name.

    A2 is Table 37 read directly. A3 and A4 are the air tables' processor
    limits; the fan named there is the HPR Silver fan, and where Table 37
    already asks for a stronger one the twin reports the stronger (its
    reading: neither table says how the two combine).

    A thin adapter: the answer is ``twinkit.restrictions.build_verdict`` over
    ``RESTRICTIONS``, put back into this twin's ``Verdict``.
    """
    CPU_BY_MODEL[cpu], CHASSIS_BY_ID[chassis], ASHRAE_BY_ID[ashrae]
    code = cell(cpu, chassis)
    answer = build_verdict(RESTRICTIONS, (_order_part(cpu, chassis), _air_part(chassis)), ashrae)
    if answer.verdict == _NOT_LISTED:
        return Verdict(cpu, chassis, ashrae, NOT_LISTED, "", None, "")
    if answer.verdict == LIQUID:
        return Verdict(cpu, chassis, ashrae, DLC_REQUIRED, "", None, code)
    if answer.verdict == _NOT_SUPPORTED:
        return Verdict(cpu, chassis, ashrae, NOT_SUPPORTED, "", None, code)
    kind = AIR_RESTRICTED if answer.limit_part else AIR
    return Verdict(cpu, chassis, ashrae, kind, answer.verdict[len("fan:"):], int(answer.limit_c), code)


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
