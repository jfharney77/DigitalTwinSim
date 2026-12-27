"""Dell's processor list and air-cooling thermal tables for the R860, on the
shared ``twinkit.restrictions.Matrix`` (``docs/THERMAL_RESTRICTIONS.md``).

Pure: no IO, no clock, no randomness. Every cell was read by eye on
2026-12-19 from Dell's R860 Technical Guide, Rev. A05:

* Table 3: the ten supported processors, their cores and TDP.
* Table 44: the highest ambient temperature for each processor in each of
  nine drive layouts, air cooled. The direct liquid cooling table (45) is not
  transcribed: both of the twin's builds are air cooled.
* Tables 34 to 36: the ASHRAE classes and each one's altitude slope.
* Tables 46 and 47: the written rules for the 2.5-inch chassis.

Dell's tables disagree in one place and the twin keeps both. For a processor
of 330 W or more, Table 44 gives 35 °C in the 16 x 2.5-inch NVMe, 16 x and 8 x
2.5-inch SAS chassis; Tables 46 and 47 say "Maximum 30°C for CPU >= 330 W"
for the same chassis. The shared function takes the lowest, so a build is
judged at 30 °C and the note says which tables differ.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import Cell, Ceiling, EnvClass, Matrix, build_ceiling

_GUIDE = "Technical Guide A05"
T3 = f"{_GUIDE}, Table 3"
T44 = f"{_GUIDE}, Table 44"
T46 = f"{_GUIDE}, Table 46"
T47 = f"{_GUIDE}, Table 47"


class Processor(NamedTuple):
    id: str
    cores: int
    tdp_w: int
    #: Table 44, °C, one per entry of :data:`LAYOUTS`.
    ambient_c: tuple[int, ...]


#: Table 44's columns, in order: (id, label).
LAYOUTS: tuple[tuple[str, str], ...] = (
    ("24n", "24 x 2.5-inch NVMe"),
    ("16s8n", "16 x 2.5-inch SAS + 8 x 2.5-inch NVMe"),
    ("24s", "24 x 2.5-inch SAS"),
    ("24s2r", "24 x 2.5-inch SAS + rear 2 x 2.5-inch"),
    ("24s4r", "24 x 2.5-inch SAS + rear 4 x E3.S"),
    ("16n", "16 x 2.5-inch NVMe"),
    ("16s", "16 x 2.5-inch SAS"),
    ("8s", "8 x 2.5-inch SAS"),
    ("8e", "8 x E3.S"),
)
LAYOUT_LABEL = dict(LAYOUTS)

_MID = (35,) * 9
_HOT = (30, 30, 30, 30, 30, 35, 35, 35, 35)

PROCESSORS: tuple[Processor, ...] = (
    Processor("8490H", 60, 350, _HOT),
    Processor("8468H", 48, 330, _HOT),
    Processor("8460H", 40, 330, _HOT),
    Processor("8454H", 32, 270, _MID),
    Processor("8450H", 28, 250, _MID),
    Processor("8444H", 16, 270, _MID),
    Processor("6448H", 32, 250, _MID),
    Processor("6434H", 8, 195, (35, 35, 40, 35, 35, 35, 40, 40, 35)),
    Processor("6418H", 24, 185, (35, 35, 40, 35, 35, 35, 40, 40, 35)),
    Processor("6416H", 18, 165, (35, 35, 45, 35, 35, 35, 45, 45, 35)),
)
BY_ID = {p.id: p for p in PROCESSORS}

#: Tables 46 and 47 are headed with these layouts; the rear-drive and E3.S
#: layouts are in neither heading.
_T46 = ("24n", "16s8n", "16n")
_T47 = ("16s", "8s")
HOT_CPU_W = 330
HOT_CPU_MAX_C = 30


def part(cpu: str, layout: str) -> str:
    return f"{cpu}@{layout}"


def rule_part(layout: str) -> str:
    return f"330W+@{layout}"


def _ceilings() -> dict[str, Cell]:
    out = {}
    for p in PROCESSORS:
        for (layout, _), temp in zip(LAYOUTS, p.ambient_c, strict=True):
            out[part(p.id, layout)] = Cell(f"max:{temp}", "", T44)
    for layouts, table in ((_T46, T46), (_T47, T47)):
        for layout in layouts:
            out[rule_part(layout)] = Cell(
                f"max:{HOT_CPU_MAX_C}", "Maximum 30°C for CPU >= 330 W", table)
    return out


RESTRICTIONS = Matrix(
    product="PowerEdge R860",
    source="Dell PowerEdge R860 Technical Guide, Rev. A05, read 2026-12-19",
    classes=(
        EnvClass("A2", 10, 35, 900, 300, f"{_GUIDE}, Table 34"),
        EnvClass("A3", 5, 40, 900, 175, f"{_GUIDE}, Table 35"),
        EnvClass("A4", 5, 45, 900, 125, f"{_GUIDE}, Table 36"),
    ),
    parts={},
    ceilings=_ceilings(),
)


def parts_for(cpu: str, layout: str) -> list[str]:
    """The rows that judge a processor in a layout: Table 44's cell and, for
    330 W or more, the written rule where one covers the layout."""
    rows = [part(cpu, layout)]
    if BY_ID[cpu].tdp_w >= HOT_CPU_W and rule_part(layout) in RESTRICTIONS.ceilings:
        rows.append(rule_part(layout))
    return rows


def inlet(cpu: str, layout: str, altitude_m: float = 0) -> Ceiling:
    """The highest inlet temperature Dell's tables allow."""
    return build_ceiling(RESTRICTIONS, parts_for(cpu, layout), altitude_m)


def inlet_note(cpu: str, layout: str) -> str:
    """One sentence saying which table the limit came from, and where two
    of Dell's tables differ."""
    p = BY_ID[cpu]
    printed = p.ambient_c[[l for l, _ in LAYOUTS].index(layout)]
    rows = parts_for(cpu, layout)
    if len(rows) == 1:
        return f"{printed} °C: {T44}."
    rule = RESTRICTIONS.ceilings[rows[1]]
    if printed == HOT_CPU_MAX_C:
        return f"{printed} °C: Table 44, and {rule.table.split(', ')[1]} agrees ({_GUIDE})."
    return (f"{HOT_CPU_MAX_C} °C: {rule.table.split(', ')[1]} caps processors of 330 W or more there, "
            f"while Table 44 prints {printed} °C for the same chassis ({_GUIDE}). The twin takes the lower.")
