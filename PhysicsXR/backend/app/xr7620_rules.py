"""Dell's thermal restriction tables for the PowerEdge XR7620, as data on the
shared ``twinkit.restrictions`` type, and ``ceiling_c(cfg, altitude_m)``: the
highest inlet temperature the tables support for one build, the part that
sets it, and the table that says so.

**Source.** The *PowerEdge XR7620 Installation and Service Manual*, read on
2026-12-10 as web pages on dell.com: the "Thermal restriction matrix" topic
(Tables 1 to 13), "Environmental specifications", "GPU specifications",
"PSU specifications" and "Cooling fan specifications". The table numbers
below are the manual's. The *Technical Guide* that DCI-107 was specified
from (Rev. A03, December 2024; its Tables 20, 48, 49, 51, 54, 55) still
returns HTTP 403 to an automated read and was not used.

**How the tables were read.** The page's tables arrive as flattened text:
cell texts in order, empty cells dropped, merged cells written once. Where a
row's cells were fewer than its columns, the column each belongs to is
inferred. Two readings are the twin's, not the page's:

* **Table 6, the four 300 W-class cards.** The text runs "Nvidia GPU L4 /
  Only support up to 35°C with CPU ≤ 185 W. / Not supported. / Support up to
  45°C. / Nvidia GPU A100 80G / A30 / A800 / Intel Ponte Vecchio (PVC)
  300 W / Nvidia GPU L40S 350 W / Support up to 40°C." The twin reads the
  45 °C cell as the A100, A30, A800 and PVC rows' merged cell and the 40 °C
  cell as the L40S's, which is also how DCI-107's spec read the guide. The
  other reading, all five cards at 40 °C, cannot be ruled out from the text;
  every line that quotes one of the four cards says so (``caveat``).
* **A part with no row in a table is unrestricted in that table's classes.**
  Table 6 lists cards, U.2 drives and COMM cards only, so E3.S drives,
  Micron M.2 drives and optics beside full-length cards take the class
  ceiling. Table 9 does the same for E3.S and SFP on the rear-accessed side.

**What the manual settles.**

* **DCI-107's "Table 48 against Table 49".** Table 1 lists the 125 W
  4509Y, the 165 W 4416+ and the 185 W 5418Y and 6426Y on the standard heat
  sink at every class through Edge2. The guide's line as transcribed (A3
  needs processors under 185 W, A4 at most 120 W) has no counterpart here,
  so the twin follows Table 1. The 195 W 6526Y is supported through A4 and
  not at Edge1 or Edge2; the 225 W 6448Y at A2 only.
* **The L40S processor limit.** No table ties the L40S to a processor
  wattage. The "CPU ≤ 185 W" condition is Table 6's, on the A2 and L4 rows
  beside full-length cards. With full-length cards Table 4 holds a 195 W
  part to A2 (35 °C) and refuses a 225 W part, whatever the card.
* **Full-length cards remove the Edge classes.** Tables 4 to 6 have A2, A3
  and A4 columns only, so every full-length card is not supported at Edge1
  and Edge2 (Table 6).
* **The rear-accessed side.** "Rear accessed configuration supports only up
  to 45°C" (the bullet list under Table 12), and Tables 7 to 9 have A2 to A4
  columns. Without full-length cards the twin carries Tables 7 and 9. With
  full-length cards (Tables 10 to 12) the card rows did not survive
  flattening in a readable order ("Nvidia GPU L40S 350 W / A100 80G / A800 /
  Intel PVC 300 W / PVC support up to 40°C"), so a rear-accessed build with a
  full-length card is still not listed.

One assumption is the shared module's, not the manual's: the manual gives an
altitude slope for each class and none for a part's own ceiling, so a part
ceiling takes the slope of the class it falls in (``Ceiling.assumed``).

Pure: no I/O, no clock, no randomness (AST-checked in
``tests/test_xr7620_rules.py``).
"""

from __future__ import annotations

from twinkit.restrictions import Ceiling, Cell, EnvClass, Matrix, build_ceiling

MANUAL = (
    "PowerEdge XR7620 Installation and Service Manual, dell.com web topics "
    "(read 2026-12-10 as flattened text; where a row has fewer cells than "
    "columns, the column is inferred)"
)
MANUAL_URL = "https://www.dell.com/support/manuals/en-us/poweredge-xr7620/xr7620_ism/thermal-restriction-matrix?guid=guid-639b17ea-dc02-471c-aa73-210a11193469&lang=en-us"
#: Not read: Dell's asset server returns HTTP 403 to an automated read.
GUIDE_URL = "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr7620-techincal-guide.pdf"
#: What the read-out says beside every figure from this module.
READ_AS = "Dell's manual, read as flattened web text"
#: The four cards whose Table 6 cell could be read as 40 °C instead.
AMBIGUOUS_CARDS = ("a30", "a100", "a800", "intel-300")
#: The other reading of their cell, in °C.
AMBIGUOUS_ALT_C = 40

ENV = "Environmental specifications"
#: The manual's five classes. Edge1 and Edge2 share the range -5 to 55 °C and
#: differ in their maximum; above 900 m each class has its own slope.
CLASSES: tuple[EnvClass, ...] = (
    EnvClass("A2", 10, 35, 900, 300, ENV),
    EnvClass("A3", 5, 40, 900, 175, ENV),
    EnvClass("A4", 5, 45, 900, 125, ENV),
    EnvClass("Edge1", -5, 50, 900, 80, ENV),
    EnvClass("Edge2", -5, 55, 900, 80, ENV),
)
CLASS_IDS = tuple(c.id for c in CLASSES)
ASHRAE = CLASS_IDS[:3]
EDGE = CLASS_IDS[3:]
#: Maximum operating altitude in the manual, in m.
MAX_ALTITUDE_M = 3048
#: The manual: no cold start below this, in °C.
COLD_START_MIN_C = 5

#: Processor wattages the twin offers, in W, each standing for one of the
#: manual's rows: the Silver 4509Y (125), Silver 4416+ (165), Gold 6526Y
#: (195) and Gold 6448Y (225). Table 1 also lists 150 W and 185 W parts.
CPU_TIERS_W = (125, 165, 195, 225)
#: Table 6: A2 and L4 beside full-length cards need processors at most this.
FULL_LENGTH_CPU_MAX_W = 185
#: Table 9: A2 and L4 on the rear-accessed side need processors at most this.
REAR_CPU_MAX_W = 205
#: GPU specifications: "GPU power cables have a maximum capacity of 350 W".
GPU_CABLE_MAX_W = 350
#: GPU specifications: two double-width, full-length cards at most.
MAX_DOUBLE_WIDE = 2

#: Card power in W. The A30 and A100 80G from NVIDIA's product briefs, the
#: L40S and the Intel card from the names in the manual's Table 6, the A800
#: from the manual's "300 W, double-width" GPU class.
GPU_WATTS: dict[str, int] = {
    "a30": 165, "a100": 300, "a800": 300, "intel-300": 300, "l40s": 350,
}
GPU_LABELS: dict[str, str] = {
    "a30": "NVIDIA A30", "a100": "NVIDIA A100 80G", "a800": "NVIDIA A800",
    "intel-300": "Intel 300 W card", "l40s": "NVIDIA L40S",
}

PART_LABELS: dict[str, str] = {
    **{k: f"{v} (full-length GPU)" for k, v in GPU_LABELS.items()},
    "a2-l4": "A2 or L4 single-width card",
    "a2-l4-beside-full-length": "A2 or L4 card beside full-length cards",
    **{f"cpu-{w}": f"{w} W processors" for w in CPU_TIERS_W},
    "e3s": "E3.S drives",
    "u2-nvme": "2.5-inch U.2 NVMe drives",
    "micron-7400-960": "Micron 7400 960 GB drives",
    "micron-7400-480": "Micron 7400 480 GB drives",
    "qsfp70": "QSFP optics rated 70 °C",
    "qsfp85": "QSFP optics rated 85 °C",
    "sfp": "SFP optics",
    "hdd": "spinning drives",
}


def _row(table: str, supported: tuple[str, ...], classes: tuple[str, ...] = CLASS_IDS,
         note: str = "") -> dict[str, Cell]:
    """A processor row: the standard heat sink where supported, refused at
    the table's other classes. Classes the table has no column for are left
    out, so the shared module reads them as not listed."""
    return {
        c: Cell("std", "standard heat sink", table) if c in supported
        else Cell("not-supported", note, table)
        for c in classes
    }


def _free(table: str, classes: tuple[str, ...], note: str) -> dict[str, Cell]:
    """A part the table has no row for: unrestricted in its classes."""
    return {c: Cell("std", note, table) for c in classes}


_NO_ROW_6 = "no row in Table 6: unrestricted at A2 to A4 (the twin's reading)"
_NO_ROW_9 = "no row in Table 9: unrestricted at A2 to A4 (the twin's reading)"
#: A full-length card's row in Table 6: listed at A2 to A4 (its ceiling is
#: in ``ceilings``), with no Edge column, so refused at Edge1 and Edge2.
_NO_EDGE = {
    **{c: Cell("std", "", "Table 6") for c in ASHRAE},
    **{c: Cell("not-supported", "", "Table 6") for c in EDGE},
}

#: Front-accessed, no full-length card: Tables 1 (processors) and 3.
FRONT = Matrix(
    product="PowerEdge XR7620, front-accessed, no full-length card",
    source=MANUAL,
    classes=CLASSES,
    parts={
        "cpu-125": _row("Table 1", CLASS_IDS),
        "cpu-165": _row("Table 1", CLASS_IDS),
        "cpu-195": _row("Table 1", ASHRAE),
        "cpu-225": _row("Table 1", ("A2",)),
    },
    ceilings={
        "a2-l4": Cell("max:45", "no full-length cards fitted", "Table 3"),
        "e3s": Cell("max:45", "", "Table 3"),
        "u2-nvme": Cell("max:40", "Hynix PE8010 drives: 35 °C", "Table 3"),
        "micron-7400-960": Cell("max:50", "", "Table 3"),
        "micron-7400-480": Cell("max:55", "", "Table 3"),
        "qsfp70": Cell("max:50", "", "Table 3"),
        "qsfp85": Cell("max:55", "", "Table 3"),
        "sfp": Cell("max:55", "", "Table 3"),
    },
)

#: Front-accessed with full-length cards: Tables 4 (processors) and 6. The
#: tables have no Edge columns, so each card refuses Edge1 and Edge2.
FRONT_FULL = Matrix(
    product="PowerEdge XR7620, front-accessed, with full-length cards",
    source=MANUAL,
    classes=CLASSES,
    parts={
        "cpu-125": _row("Table 4", ASHRAE, ASHRAE),
        "cpu-165": _row("Table 4", ASHRAE, ASHRAE),
        "cpu-195": _row("Table 4", ("A2",), ASHRAE),
        "cpu-225": _row("Table 4", (), ASHRAE,
                        "the row reads 'Not supported' twice across A2 to A4"),
        **{k: dict(_NO_EDGE) for k in GPU_WATTS},
        "a2-l4-beside-full-length": dict(_NO_EDGE),
        **{k: _free("Table 6", ASHRAE, _NO_ROW_6)
           for k in ("e3s", "micron-7400-960", "micron-7400-480", "qsfp70", "qsfp85", "sfp")},
    },
    ceilings={
        **{k: Cell("max:45", "", "Table 6") for k in AMBIGUOUS_CARDS},
        "l40s": Cell("max:40", "", "Table 6"),
        "a2-l4-beside-full-length": Cell(
            "max:35", f"CPU ≤ {FULL_LENGTH_CPU_MAX_W} W", "Table 6"
        ),
        "u2-nvme": Cell("max:40", "Hynix PE8010 drives: 35 °C", "Table 6"),
    },
)

_REAR_CLASSES = tuple(c for c in CLASSES if c.id in ASHRAE)

#: Rear-accessed, no full-length card: Tables 7 (processors) and 9. A card
#: id is in neither table, so a rear build with a full-length card is not
#: listed (Table 12 could not be read in order).
REAR = Matrix(
    product="PowerEdge XR7620, rear-accessed, no full-length card",
    source=MANUAL,
    classes=_REAR_CLASSES,
    parts={
        "cpu-125": _row("Table 7", ASHRAE, ASHRAE),
        "cpu-165": _row("Table 7", ASHRAE, ASHRAE),
        "cpu-195": _row("Table 7", ("A2",), ASHRAE),
        "cpu-225": _row("Table 7", ("A2",), ASHRAE),
        "qsfp70": {c: Cell("not-supported", "70 °C optics", "Table 9") for c in ASHRAE},
        **{k: _free("Table 9", ASHRAE, _NO_ROW_9) for k in ("e3s", "sfp")},
    },
    ceilings={
        "a2-l4": Cell("max:35", f"CPU ≤ {REAR_CPU_MAX_W} W", "Table 9"),
        "u2-nvme": Cell("max:35", "", "Table 9"),
        "micron-7400-960": Cell("max:35", "", "Table 9"),
        "micron-7400-480": Cell("max:35", "", "Table 9"),
        "qsfp85": Cell("max:45", "", "Table 9"),
    },
)

MATRICES = {("front", False): FRONT, ("front", True): FRONT_FULL,
            ("rear", False): REAR, ("rear", True): REAR}


def matrix_for(cfg: object) -> Matrix:
    """The tables that rate this build: the chassis side, and whether a
    full-length card is fitted."""
    return MATRICES[(str(cfg.access), bool(int(cfg.accels_double_wide)))]


def parts_of(cfg: object) -> list[str]:
    """The build's part ids, in the order ties are settled: cards first, then
    processors, drives and optics."""
    parts: list[str] = []
    double = int(cfg.accels_double_wide)
    if double:
        parts.append(str(cfg.gpu_model))
    if int(cfg.accels_single_wide):
        parts.append("a2-l4-beside-full-length" if double else "a2-l4")
    parts.append(f"cpu-{int(cfg.cpu_tdp_w)}")
    if int(cfg.drives):
        parts.append("hdd" if cfg.drive_type == "hdd" else str(cfg.storage_media))
    if cfg.optics != "none":
        parts.append(str(cfg.optics))
    return parts


def ceiling_c(cfg: object, altitude_m: float = 0) -> Ceiling:
    """The build's inlet ceiling at an altitude, from Dell's tables: the limit
    in °C, the binding part (``""`` when the class itself binds), its table
    and note. ``limit_c`` is None when a part is refused or not listed."""
    return build_ceiling(matrix_for(cfg), parts_of(cfg), altitude_m)


def caveat(ceiling: Ceiling) -> str:
    """How far to trust the cell that binds, in words for a log line."""
    if ceiling.part in AMBIGUOUS_CARDS and ceiling.table == "Table 6":
        return (
            f"{READ_AS}; this card's Table 6 cell could also be read as "
            f"{AMBIGUOUS_ALT_C} °C"
        )
    return READ_AS


def binding_label(ceiling: Ceiling) -> str:
    """The binding part in words."""
    if ceiling.part:
        return PART_LABELS.get(ceiling.part, ceiling.part)
    return f"no part: the {ceiling.class_id} class itself"


def describe(cfg: object, altitude_m: float = 0) -> str:
    """One sentence for a log line or a rule: the ceiling, what sets it, and
    which table says so."""
    c = ceiling_c(cfg, altitude_m)
    where = "at or below 900 m" if altitude_m <= 900 else f"at {altitude_m:g} m"
    if c.limit_c is None:
        reason = "not listed in" if c.verdict == "not-listed" else "not supported by"
        table = f" ({c.table})" if c.table else ""
        return (
            f"Dell's tables give this build no ceiling: {binding_label(c)} "
            f"is {reason} the {cfg.access}-accessed tables{table}."
        )
    text = (
        f"Dell's tables put this build's ceiling at {c.limit_c:.1f} °C {where}, "
        f"set by {binding_label(c)} ({c.table})."
    )
    if c.note:
        text += f" Condition: {c.note}."
    if altitude_m > 900:
        slope = f"1 °C per {c.derate_m_per_c} m, the {c.slope_class_id} slope"
        text += (
            f" That is {c.sea_level_c:g} °C less {slope}"
            + (", applied to a part ceiling by the twin's assumption." if c.assumed else ".")
        )
    return text
