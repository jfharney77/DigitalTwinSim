"""One thermal-restriction matrix type for every server twin.

Dell publishes the same kind of table for each PowerEdge server: which parts
are supported at which ASHRAE or edge class, with which fan or heat sink, how
hot a part may run at all, and how far each class's ceiling falls with
altitude. A twin transcribes those tables into a :class:`Matrix` and calls
the three functions here. It does not write its own rule engine.

    MATRIX = Matrix(
        product="PowerEdge R6725",
        source="Installation and Service Manual, Rev. A06, November 2025",
        classes=(EnvClass("A2", 10, 35, 900, 300, "Table 27"), ...),
        parts={"9755@10x25": {"A2": Cell("liquid", "Require DLC", "Table 37")}},
        ceilings={"9355@4x35": Cell("max:30", "the ** mark", "Table 37")},
    )
    build_verdict(MATRIX, ["9755@10x25"], "A2").verdict   # "liquid"

Two rules hold everywhere:

* **Every cell and every class names its source table.** A cell with an empty
  ``table`` is not allowed; ``twinkit.testing.assert_matrix_sourced`` fails
  on one.
* **The altitude slope is a field of the class, never one constant.** A
  manual may give 300 m per degree for every class (the R6725's does) or a
  different slope for each (the XR7620's guide gives 300, 175, 125 and 80 m),
  and the reviewer has to fill it in per class either way.

What the type does not do: model footnotes as logic. A condition such as
"processors of 185 W or less" is a ``note`` on the cell, and a product whose
tables split by chassis side carries one matrix per side.

One assumption lives here and nowhere else. Where a part's ceiling is a
temperature ("up to 45 °C") and the manual gives altitude slopes only for
classes, :func:`build_ceiling` derates the part's ceiling with the slope of
the class it falls in, and marks the result ``assumed``. Change it in
:func:`slope_class` when a manual says otherwise.

Pure: no I/O, no clock, no randomness (AST-checked in
``twinkit/tests/test_restrictions.py``). It imports only ``typing``, so an
engine may import it and still pass ``assert_engine_is_pure``.
"""

from __future__ import annotations

from typing import Iterable, NamedTuple

__all__ = [
    "EnvClass",
    "Cell",
    "Matrix",
    "BuildVerdict",
    "Ceiling",
    "STD",
    "AIR_RESTRICTED",
    "LIQUID",
    "NOT_SUPPORTED",
    "NOT_LISTED",
    "REFUSED",
    "VERDICT_PREFIXES",
    "is_verdict",
    "cell_max_c",
    "strictness",
    "class_max_c",
    "slope_class",
    "build_verdict",
    "build_ceiling",
]

STD = "std"
AIR_RESTRICTED = "air-restricted"
LIQUID = "liquid"
NOT_SUPPORTED = "not-supported"
NOT_LISTED = "not-listed"
#: The two verdicts under which the build cannot be ordered as picked.
REFUSED = (NOT_SUPPORTED, NOT_LISTED)
#: Verdicts that carry a value after a colon: a fan tier, a heat sink kind, a
#: temperature in °C.
VERDICT_PREFIXES = ("fan:", "heatsink:", "max:")


class EnvClass(NamedTuple):
    """One environmental class as the manual prints it."""

    id: str              # "A2", "A3", "A4", "Edge1", "Edge2", ...
    min_c: float         # °C, continuous operation
    max_c: float         # °C, at or below ``derate_above_m``
    derate_above_m: int  # m; usually 900
    derate_m_per_c: int  # m of altitude per 1 °C taken off, for this class
    table: str           # the table (or section) the row was read from


class Cell(NamedTuple):
    """One cell of a restriction table."""

    verdict: str  # "std" | "fan:<tier>" | "heatsink:<kind>" | "air-restricted"
                  # | "liquid" | "max:<°C>" | "not-supported" | "not-listed"
    note: str     # a condition the table attaches, such as "CPU <= 185 W"
    table: str    # the source table; required


class Matrix(NamedTuple):
    """A product's restriction tables.

    ``parts`` holds the cells that depend on the class (part id, then class
    id). ``ceilings`` holds the parts the manual limits by temperature rather
    than by class, as ``max:<°C>`` cells. A part may appear in either or both;
    a part in neither is not listed. ``fan_tiers`` orders the product's fan
    names from weakest to strongest so that two ``fan:`` cells can be
    compared; a tier it does not name ranks below every tier it does.
    """

    product: str
    source: str                          # document title, revision, date
    classes: tuple[EnvClass, ...]
    parts: dict[str, dict[str, Cell]]
    ceilings: dict[str, Cell]
    fan_tiers: tuple[str, ...] = ()


class BuildVerdict(NamedTuple):
    """What the tables say about one build at one class."""

    class_id: str
    verdict: str            # the strictest cell over the build's parts
    part: str               # the part whose cell that is; "" for an empty build
    note: str
    table: str
    #: The inlet limit in °C at this altitude: the class's derated maximum, or
    #: a part's lower ceiling. None when the build is refused.
    limit_c: float | None
    limit_part: str         # the part whose ceiling is the limit; "" = the class
    limit_table: str
    #: True when ``limit_c`` is a part ceiling derated with a class's slope.
    assumed: bool

    @property
    def refused(self) -> bool:
        return self.verdict in REFUSED


class Ceiling(NamedTuple):
    """The highest inlet temperature the tables support for one build."""

    limit_c: float | None   # °C at this altitude; None when the build is refused
    sea_level_c: float | None  # the same limit at or below the derate altitude
    class_id: str           # the highest class every part's cells support; "" if none
    part: str               # the binding part; "" when the class itself binds
    note: str
    table: str              # the binding cell's table, or the class's
    verdict: str            # "max:<°C>" | "not-supported" | "not-listed"
    slope_class_id: str     # the class whose altitude slope was applied
    derate_m_per_c: int     # that slope; 0 when refused
    #: True when a class's slope was applied to a part's ceiling, which the
    #: manual does not state. False when the class's own maximum binds.
    assumed: bool

    @property
    def refused(self) -> bool:
        return self.limit_c is None


def is_verdict(text: str) -> bool:
    """Is ``text`` one of the verdict strings a cell may carry?"""
    if text in (STD, AIR_RESTRICTED, LIQUID, NOT_SUPPORTED, NOT_LISTED):
        return True
    if text.startswith("max:"):
        return cell_max_c(text) is not None
    return any(text.startswith(p) and len(text) > len(p) for p in VERDICT_PREFIXES)


def cell_max_c(verdict: str) -> float | None:
    """The temperature in a ``max:<°C>`` verdict, or None for any other."""
    if not verdict.startswith("max:"):
        return None
    try:
        return float(verdict[4:])
    except ValueError:
        return None


def strictness(verdict: str, fan_tiers: tuple[str, ...] = ()) -> tuple[int, int]:
    """Sort key for verdicts, weakest first.

    std < fan < heat sink < air-restricted and max < liquid < not-listed <
    not-supported. A part the tables do not list makes the whole build
    not-listed whatever the other parts say, except that a part the tables
    refuse outright refuses the build: that answer does not depend on the
    missing row.
    """
    if verdict.startswith("fan:"):
        tier = verdict[4:]
        return (1, fan_tiers.index(tier) + 1 if tier in fan_tiers else 0)
    if verdict.startswith("heatsink:"):
        return (2, 0)
    if verdict.startswith("max:"):
        return (3, 0)
    order = {STD: 0, AIR_RESTRICTED: 3, LIQUID: 4, NOT_LISTED: 5, NOT_SUPPORTED: 6}
    return (order[verdict], 0)


def class_max_c(cls: EnvClass, altitude_m: float = 0) -> float:
    """The class's maximum inlet temperature at an altitude, in °C."""
    return cls.max_c - max(0.0, altitude_m - cls.derate_above_m) / cls.derate_m_per_c


def _class(matrix: Matrix, cls_id: str) -> EnvClass:
    for cls in matrix.classes:
        if cls.id == cls_id:
            return cls
    raise KeyError(cls_id)


def slope_class(matrix: Matrix, temp_c: float) -> EnvClass:
    """The class whose altitude slope a part ceiling of ``temp_c`` takes: the
    lowest class whose maximum reaches it, or the highest class when none
    does. This is the assumption the module docstring names."""
    by_max = sorted(matrix.classes, key=lambda c: c.max_c)
    for cls in by_max:
        if cls.max_c >= temp_c:
            return cls
    return by_max[-1]


def _cell(matrix: Matrix, part: str, cls_id: str) -> Cell | None:
    """The part's cell for the class. None means the part is judged only by
    its ceiling. A part in neither table, or with no cell for this class, is
    not listed."""
    row = matrix.parts.get(part)
    if row is None:
        if part in matrix.ceilings:
            return None
        return Cell(NOT_LISTED, "", "")
    return row.get(cls_id, Cell(NOT_LISTED, "", ""))


def _limits(
    matrix: Matrix, parts: list[str], cls: EnvClass, altitude_m: float
) -> list[tuple[float, float, str, Cell | None, EnvClass]]:
    """Every candidate for the inlet limit, the class first, then each part's
    temperature cell in build order: (derated °C, sea-level °C, part, cell,
    the class whose slope was applied)."""
    out = [(class_max_c(cls, altitude_m), float(cls.max_c), "", None, cls)]
    for part in parts:
        cells = [matrix.ceilings.get(part), matrix.parts.get(part, {}).get(cls.id)]
        for found in cells:
            temp = cell_max_c(found.verdict) if found is not None else None
            if temp is None:
                continue
            slope = slope_class(matrix, temp)
            derated = temp - max(0.0, altitude_m - slope.derate_above_m) / slope.derate_m_per_c
            out.append((derated, temp, part, found, slope))
    return out


def build_verdict(
    matrix: Matrix, parts: Iterable[str], cls_id: str, altitude_m: float = 0
) -> BuildVerdict:
    """The strictest cell over a build's parts at one class, with the part
    that binds and its table. Ties go to the earlier part. Raises ``KeyError``
    for a class the matrix does not declare."""
    cls = _class(matrix, cls_id)
    parts = list(parts)
    worst_part, worst = "", Cell(STD, "", cls.table)
    worst_key = (-1, 0)
    for part in parts:
        found = _cell(matrix, part, cls_id)
        if found is None:
            continue
        key = strictness(found.verdict, matrix.fan_tiers)
        if key > worst_key:
            worst_part, worst, worst_key = part, found, key
    if worst.verdict in REFUSED:
        return BuildVerdict(cls_id, worst.verdict, worst_part, worst.note, worst.table,
                            None, "", "", False)
    limit, _sea, limit_part, limit_cell, _slope = min(
        _limits(matrix, parts, cls, altitude_m), key=lambda c: c[0]
    )
    return BuildVerdict(
        cls_id, worst.verdict, worst_part, worst.note, worst.table,
        limit, limit_part, limit_cell.table if limit_cell is not None else cls.table,
        limit_cell is not None,
    )


def build_ceiling(matrix: Matrix, parts: Iterable[str], altitude_m: float = 0) -> Ceiling:
    """The highest inlet temperature the tables support for a build.

    First the highest class at which no part's cell refuses the build, then
    every part ceiling, each derated to the altitude with its own slope; the
    lowest wins and ties go to the class, then to the earlier part. Because
    the slopes differ, the binding part can change with altitude.
    """
    parts = list(parts)
    by_max = sorted(matrix.classes, key=lambda c: c.max_c)
    verdicts = [build_verdict(matrix, parts, cls.id, altitude_m) for cls in by_max]
    supported = [i for i, v in enumerate(verdicts) if not v.refused]
    if not supported:
        first = verdicts[0]
        return Ceiling(None, None, "", first.part, first.note, first.table,
                       first.verdict, "", 0, False)
    top = supported[-1]
    cls = by_max[top]
    derated, sea, part, found, slope = min(
        _limits(matrix, parts, cls, altitude_m), key=lambda c: c[0]
    )
    if found is not None:
        return Ceiling(derated, sea, cls.id, part, found.note, found.table,
                       found.verdict, slope.id, slope.derate_m_per_c, True)
    # The class binds. If a higher class exists, name the part that refused it.
    refuser = verdicts[top + 1] if top + 1 < len(verdicts) else None
    return Ceiling(
        derated, sea, cls.id,
        refuser.part if refuser is not None else "",
        refuser.note if refuser is not None else "",
        refuser.table if refuser is not None else cls.table,
        f"max:{cls.max_c:g}", cls.id, cls.derate_m_per_c, False,
    )
