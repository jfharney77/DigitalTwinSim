"""Dell's thermal tables for the PowerEdge R660xs, transcribed as data, and
the pure functions that read them.

The R660xs is a 1U two-socket Xeon server sold on price. Its manual rates
some builds for ASHRAE A3 (40 °C) and A4 (45 °C), and then derates each class
with its own altitude slope: A2 by 1 °C per 300 m, A3 by 1 °C per 175 m, A4
by 1 °C per 125 m, all above 900 m. The steeper slopes catch up: A3 meets A2
at 3,000 m, A4 meets A2 at about 3,043 m and A3 at 3,087.5 m. At the top of
the server's altitude range (3,048 m) the three ceilings are within 0.11 °C
of each other, so a build that paid for A3 or A4 has bought nothing there.

Sources (each cell names its table):

* **Installation and Service Manual, environmental specifications**
  (``ISM_ENV_URL``, opened 2026-12-10): Tables 1 to 3 (classes and slopes),
  Table 5 (3,048 m).
* **Installation and Service Manual, thermal restrictions**
  (``ISM_THERMAL_URL``, read 2026-12-10 only through a summarising reader, so
  every cell from it is marked ``summarised``): Tables 1 and 2 (the maximum
  ambient per configuration and processor TDP, with fan and heat sink) and
  Tables 6 to 11 (the A3 and A4 lists: no backplane, A3 up to 185 W and A4
  up to 135 W; every backplane configuration, A3 up to 150 W and no A4).
* **Dell US product page** (``PRODUCT_URL``, read 2026-12-10): up to two 5th
  generation Xeon Scalable processors, up to 28 cores; the front and rear
  drive options; up to 7 fans. It shows no price.

Pure: no I/O, no clock, no randomness (AST-checked in ``tests/test_rules.py``).
"""

from __future__ import annotations

import math
from typing import NamedTuple

from twinkit.restrictions import Cell, EnvClass, Matrix, build_verdict, class_max_c, slope_class

PRODUCT_URL = "https://www.dell.com/en-us/shop/ipovw/poweredge-r660xs"
ISM_ENV_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r660xs/r660xs_ism_pub/environmental-specifications?guid=guid-8fbad8da-68f5-43f2-8963-f9e467547801&lang=en-us"
ISM_THERMAL_URL = "https://www.dell.com/support/manuals/en-us/poweredge-r660xs/r660xs_ism_pub/thermal-restrictions?guid=guid-088fc221-d35c-4616-b743-69036acea790&lang=en-us"

_ISM = "Installation and Service Manual"
ENV = f"{_ISM}, environmental specifications"
THERMAL = f"{_ISM}, thermal restrictions (summarised)"

CLASSES = (
    EnvClass("A2", 10, 35, 900, 300, f"{ENV}, Table 1"),
    EnvClass("A3", 5, 40, 900, 175, f"{ENV}, Table 2"),
    EnvClass("A4", 5, 45, 900, 125, f"{ENV}, Table 3"),
)
CLASS_IDS = tuple(c.id for c in CLASSES)
CLASS_BY_ID = {c.id: c for c in CLASSES}
MAX_ALTITUDE_M = 3048          # Table 5
DERATE_ABOVE_M = 900

#: The processor TDP rows of Tables 1 and 2, in watts.
TDPS = (125, 135, 150, 165, 185, 195, 205, 225)


class Config(NamedTuple):
    id: str
    label: str
    table: str
    rear: bool
    backplane: bool


CONFIGS: tuple[Config, ...] = (
    Config("none", "No backplane", "Table 1", False, False),
    Config("4x35", "4 x 3.5-inch", "Table 1", False, True),
    Config("4x35-rear", "4 x 3.5-inch with 2 rear drives", "Table 1", True, True),
    Config("8x25-sas3", "8 x 2.5-inch SAS3", "Table 1", False, True),
    Config("8x25-sas3-rear", "8 x 2.5-inch SAS3 with rear drives", "Table 1", True, True),
    Config("10x25-sas4", "10 x 2.5-inch SAS4", "Table 2", False, True),
    Config("10x25-sas4-rear", "10 x 2.5-inch SAS4 with rear drives", "Table 2", True, True),
    Config("8x25-nvme", "8 x 2.5-inch NVMe", "Table 2", False, True),
    Config("8x25-nvme-rear", "8 x 2.5-inch NVMe with rear drives", "Table 2", True, True),
    Config("10x25-nvme", "10 x 2.5-inch NVMe", "Table 2", False, True),
    Config("10x25-nvme-rear", "10 x 2.5-inch NVMe with rear drives", "Table 2", True, True),
)
CONFIG_BY_ID = {c.id: c for c in CONFIGS}

#: Table 1, maximum ambient in °C per configuration and TDP (None: marked
#: "*", not supported). Fan / heat sink, where the summary gave it.
_T1: dict[str, tuple[int | None, ...]] = {
    #               125 135 150 165 185 195 205 225
    "none":           (45, 45, 40, 40, 40, 35, 35, 35),
    "4x35":           (40, 40, 40, 35, 35, 35, 35, None),
    "4x35-rear":      (35, 35, 35, 35, 35, 35, 35, None),
    "8x25-sas3":      (40, 40, 40, 35, 35, 35, 35, 35),
    "8x25-sas3-rear": (35, 35, 35, 35, 35, 35, 35, 35),
}
#: Table 2 (HPR Gold fans): without rear drives 40 °C up to 150 W and 35 °C
#: from 165 W; with rear drives 35 °C up to 185 W and 30 °C from 195 W.
_T2_FRONT = (40, 40, 40, 35, 35, 35, 35, 35)
_T2_REAR = (35, 35, 35, 35, 35, 30, 30, 30)
_FANS: dict[tuple[str, int], str] = {
    ("none", 125): "STD fan, STD heat sink", ("none", 135): "STD fan, STD heat sink",
    ("none", 150): "STD fan, STD heat sink", ("none", 165): "STD fan, HPR heat sink",
    ("8x25-sas3", 195): "Gold fan, HPR heat sink (Intel 6434, 6526Y, 6534)",
    ("8x25-sas3", 205): "STD fan, HPR heat sink", ("8x25-sas3", 225): "Gold fan, HPR heat sink",
    ("8x25-sas3-rear", 125): "Gold fan, STD heat sink",
}


def table_max_c(config: str, tdp: int) -> int | None:
    """Tables 1 and 2: the configuration's maximum ambient at that TDP."""
    i = TDPS.index(tdp)
    cfg = CONFIG_BY_ID[config]
    if cfg.table == "Table 1":
        return _T1[config][i]
    return (_T2_REAR if cfg.rear else _T2_FRONT)[i]


def fan_note(config: str, tdp: int) -> str:
    if CONFIG_BY_ID[config].table == "Table 2":
        return "HPR Gold fan"
    return _FANS.get((config, tdp), "fan and heat sink not transcribed")


#: Tables 6 to 11 as read: the TDP above which A3 and A4 are refused.
#: None: the class is refused for the configuration whatever the TDP.
A3_MAX_W = {"none": 185, "backplane": 150}
A4_MAX_W = {"none": 135, "backplane": None}


def _class_cell(config: str, tdp: int, cls: EnvClass) -> Cell:
    cfg = CONFIG_BY_ID[config]
    top = table_max_c(config, tdp)
    if top is None:
        return Cell("not-supported", f"{cfg.label} at {tdp} W is marked * in Table 1", f"{THERMAL}, Table 1")
    if cls.id == "A2":
        return Cell("std", fan_note(config, tdp), f"{THERMAL}, {cfg.table}")
    limit = (A3_MAX_W if cls.id == "A3" else A4_MAX_W)["none" if not cfg.backplane else "backplane"]
    lists = f"{THERMAL}, Tables 6 to 11 ({cls.id})"
    if cfg.rear:
        return Cell("not-supported", "rear drives: no rear storage above A2", lists)
    if limit is None:
        return Cell("not-supported", f"{cls.id} is not supported with a backplane", lists)
    if tdp > limit:
        return Cell("not-supported", f"CPU base TDP over {limit} W is not supported in {cls.id}", lists)
    if top < cls.max_c:
        # The twin's reading: a configuration whose Table 1 or 2 maximum is
        # below the class's cannot claim the class.
        return Cell("not-supported", f"{cfg.table} gives {top} °C, below {cls.id}'s {cls.max_c:g} °C",
                    f"{THERMAL}, {cfg.table}")
    return Cell("std", f"CPU base TDP up to {limit} W", lists)


def part_id(config: str, tdp: int) -> str:
    return f"{config}@{tdp}"


MATRIX = Matrix(
    product="PowerEdge R660xs",
    source=f"{_ISM} (dell.com, read 2026-12-10; thermal restrictions through a summarising reader)",
    classes=CLASSES,
    parts={part_id(c.id, t): {cls.id: _class_cell(c.id, t, cls) for cls in CLASSES} for c in CONFIGS for t in TDPS},
    ceilings={
        part_id(c.id, t): Cell(f"max:{table_max_c(c.id, t)}", fan_note(c.id, t), f"{THERMAL}, {c.table}")
        for c in CONFIGS for t in TDPS if table_max_c(c.id, t) is not None
    },
)


class Build(NamedTuple):
    config: str
    tdp: int
    altitude_m: int


DEFAULT_BUILD = Build("8x25-sas3", 150, 0)


def check(b: Build) -> Build:
    """``KeyError`` for anything the tables do not name."""
    CONFIG_BY_ID[b.config]
    if b.tdp not in TDPS:
        raise KeyError(b.tdp)
    if not 0 <= b.altitude_m <= MAX_ALTITUDE_M:
        raise KeyError(b.altitude_m)
    return b


def classes_allowed(config: str, tdp: int) -> list[str]:
    """The classes no cell refuses, weakest first. Empty: refused."""
    return [c.id for c in CLASSES if not build_verdict(MATRIX, [part_id(config, tdp)], c.id).refused]


def class_ceiling_c(cls_id: str, altitude_m: float) -> float:
    return class_max_c(CLASS_BY_ID[cls_id], altitude_m)


def ceiling_in_class_c(config: str, tdp: int, cls_id: str, altitude_m: float) -> float:
    """The build's ceiling if it runs under one class: the class's derated
    maximum, or, when Table 1 or 2 gives a lower maximum than the class
    (30 or 35 °C under A3, say), that maximum derated with the slope of the
    class it falls in (``twinkit.restrictions.slope_class``), whichever is
    lower. A table maximum at or above the class's never binds: running a
    40 °C build as an A2 build gives A2's line."""
    top = table_max_c(config, tdp)
    assert top is not None
    if top >= CLASS_BY_ID[cls_id].max_c:
        return class_ceiling_c(cls_id, altitude_m)
    slope = slope_class(MATRIX, top)
    table = top - max(0.0, altitude_m - slope.derate_above_m) / slope.derate_m_per_c
    return min(class_ceiling_c(cls_id, altitude_m), table)


def build_ceiling_c(config: str, tdp: int, altitude_m: float) -> tuple[float, str] | None:
    """The best ceiling over every class the build is allowed, and that
    class. A build allowed in A3 is allowed in A2, so above the crossing it
    keeps A2's line, not A3's lower one. None if refused."""
    allowed = classes_allowed(config, tdp)
    if not allowed:
        return None
    best = max(allowed, key=lambda c: (round(ceiling_in_class_c(config, tdp, c, altitude_m), 9), -CLASS_IDS.index(c)))
    return ceiling_in_class_c(config, tdp, best, altitude_m), best


class Orderable(NamedTuple):
    """One configuration and TDP against a room and a site altitude.
    "Orderable" means within Dell's ambient limit, not available to buy."""

    config: str
    tdp: int
    supported: bool            # False: marked * in Table 1
    ceiling_c: float | None
    margin_c: float | None     # ceiling minus the room
    limit_class: str           # the class whose line sets the ceiling
    lit: bool                  # the ceiling reaches the room
    lit_up_to_m: int | None    # highest whole metre at which it reaches it


#: Slack for the float arithmetic on a ceiling that equals the room.
_EPS = 1e-9


def lit_up_to_m(config: str, tdp: int, room_c: float) -> int | None:
    """The highest whole metre, up to 3,048, at which the build's ceiling
    still reaches the room; above it the build has dropped out. None if it
    does not reach the room even at sea level."""
    best: float | None = None
    top = table_max_c(config, tdp)
    for cls_id in classes_allowed(config, tdp):
        cls = CLASS_BY_ID[cls_id]
        # The same two lines ``ceiling_in_class_c`` takes the lower of.
        if top >= cls.max_c:
            lines = [(cls.max_c, cls)]
        else:
            lines = [(cls.max_c, cls), (top, slope_class(MATRIX, top))]
        if any(limit < room_c - _EPS for limit, _ in lines):
            continue
        h = min(s.derate_above_m + max(0.0, limit - room_c) * s.derate_m_per_c for limit, s in lines)
        best = h if best is None else max(best, h)
    return None if best is None else min(MAX_ALTITUDE_M, math.floor(best + 1e-6))


def orderable(room_c: float, altitude_m: float) -> list[Orderable]:
    """All 88 cells, row by configuration then by TDP, on the twin's rule:
    the best line over every class the build is allowed (``build_ceiling_c``),
    not ``twinkit.restrictions.build_ceiling``."""
    out = []
    for cfg in CONFIGS:
        for tdp in TDPS:
            got = build_ceiling_c(cfg.id, tdp, altitude_m)
            if got is None:
                out.append(Orderable(cfg.id, tdp, False, None, None, "", False, None))
                continue
            ceiling, cls = got
            out.append(Orderable(cfg.id, tdp, True, ceiling, ceiling - room_c, cls,
                                 ceiling >= room_c - _EPS, lit_up_to_m(cfg.id, tdp, room_c)))
    return out


def extended_rating_worth_c(config: str, tdp: int, altitude_m: float) -> float:
    """What A3 or A4 buys this build over running as an A2 build: its best
    ceiling minus its A2 ceiling, in °C. Zero for an A2-only build."""
    got = build_ceiling_c(config, tdp, altitude_m)
    if got is None or "A2" not in classes_allowed(config, tdp):
        return 0.0
    return got[0] - ceiling_in_class_c(config, tdp, "A2", altitude_m)


def meeting_altitude_m(a: str, b: str) -> float:
    """Where two classes' derated ceilings meet, in metres."""
    ca, cb = CLASS_BY_ID[a], CLASS_BY_ID[b]
    gap = cb.max_c - ca.max_c
    rate = 1 / cb.derate_m_per_c - 1 / ca.derate_m_per_c
    return DERATE_ABOVE_M + gap / rate


#: Every altitude at which two class lines cross, lowest first.
CROSSINGS: tuple[tuple[str, str, float], ...] = tuple(sorted(
    ((a, b, meeting_altitude_m(a, b)) for a, b in (("A2", "A3"), ("A2", "A4"), ("A3", "A4"))),
    key=lambda x: x[2],
))


def next_tdp(tdp: int) -> int | None:
    i = TDPS.index(tdp)
    return TDPS[i + 1] if i + 1 < len(TDPS) else None
