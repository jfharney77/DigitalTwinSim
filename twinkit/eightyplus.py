"""One 80 PLUS table, for every twin that turns DC load into wall power (DCI-275).

Supply efficiency is typed into at least ten backends as a list of (load
fraction, efficiency) points. The points at 20, 50 and 100 % of rated load are
nearly always an 80 PLUS grade's minimums, and each copy was typed from memory
or from another twin. This module holds the programme's own table, read once:

    from twinkit import eightyplus as ep

    ep.CERTIFIED[("platinum", "115v-internal")]   # {0.20: 0.90, 0.50: 0.92, 1.00: 0.89}

    SUPPLY = ep.SupplyCurve(
        grade="titanium", input="230v-redundant",
        light_load=((0.0, 0.85),),
        light_load_source="estimate: nothing is certified below 10 %",
        light_load_estimated=True,
    )
    ep.points(SUPPLY)             # [(0.0, 0.85), (0.10, 0.90), (0.20, 0.94), ...]
    ep.efficiency(SUPPLY, 0.35)   # straight lines between the points

Rules, the same as ``twinkit.fluids``:

* **A row is here only if its source was opened.** :data:`SOURCE` names the
  page, the date and what was found while reading it.
* **The figures are minimums a certified unit must meet**, not a measured
  curve. A twin that models a supply better than its certificate says so in
  ``above_minimum`` with a reason; :func:`points` refuses a figure there that
  is *below* the certificate.
* **Nothing is certified below the row's first load.** What a twin uses there
  goes in ``light_load`` with a source and an ``estimated`` flag.
* **The input is part of the grade.** Platinum is 90 / 92 / 89 % at 115 V and
  90 / 94 / 91 % for a 230 V redundant supply; one curve can carry two honest
  labels (90 / 92 / 89 % is also Gold at 230 V EU), which is why
  :func:`matching_rows` returns a list.

Three inputs are tabled, under the keys the catalog item uses:

==================  ====================================================
``115v-internal``   the page's "115V Internal Non-Redundant"
``230v-internal``   the page's "230V EU Internal Non-Redundant"
``230v-redundant``  the page's "230V, 277V Internal Redundant"
==================  ====================================================

The page also tables "380V DC, 800V DC, 400V and 480V Internal Redundant" and
"115V Industrial"; no twin uses either and they are not copied here.

``twinkit.psu`` (DCI-333) carries its own ``EIGHTY_PLUS_115V`` for three
grades, in percent; ``twinkit/tests/test_eightyplus.py`` pins it to this
table's 115 V rows.

Pure: no I/O, no clock, no randomness. It imports only ``typing``, so an
engine may import it and still pass ``assert_engine_is_pure``.
"""

from __future__ import annotations

from typing import Literal, NamedTuple, Sequence

__all__ = [
    "Grade", "Input", "GRADES", "INPUTS", "CERTIFIED", "SUGGESTED", "SOURCE",
    "Source", "SupplyCurve", "certified", "points", "interpolate", "efficiency",
    "matching_rows", "check_points", "assert_supply_curve_certified",
]

Grade = Literal["standard", "bronze", "silver", "gold", "platinum", "titanium", "ruby"]
Input = Literal["115v-internal", "230v-internal", "230v-redundant"]

#: Lowest grade first.
GRADES: tuple[str, ...] = ("standard", "bronze", "silver", "gold", "platinum",
                           "titanium", "ruby")
INPUTS: tuple[str, ...] = ("115v-internal", "230v-internal", "230v-redundant")


class Source(NamedTuple):
    name: str
    url: str
    read: str
    note: str


#: Where the table was read.
SOURCE = Source(
    name="CLEAResult, '80 PLUS PSU Ratings explained': the tables headed "
         "'115V Internal Non-Redundant', '230V EU Internal Non-Redundant' and "
         "'230V, 277V Internal Redundant'",
    url="https://www.clearesult.com/80plus/80plus-psu-ratings-explained",
    read="page fetched and the three tables read on 2026-12-19",
    note="CLEAResult runs the 80 PLUS programme. The page the catalog item "
         "names, /80plus/program-details, carries no table on 2026-12-19; it "
         "links this one. Above the redundant table the page says '230V - 10% "
         "efficiency criteria below Titanium are suggested': those four 10 % "
         "figures are in SUGGESTED, not CERTIFIED. The redundant table has no "
         "Standard row. Wikipedia's '80 Plus' tables, read the same day, "
         "agree cell for cell (https://en.wikipedia.org/wiki/80_Plus). No "
         "row in any of the three tables gives 94 % at full load: the "
         "'Titanium-class' 94 / 96 / 94 % two physics apps carry is above "
         "every Titanium minimum at 100 % (90 or 91 %). The power-factor "
         "requirements printed in the same cells are not copied.",
)

#: Minimum efficiency by (grade, input): {load fraction: efficiency}.
CERTIFIED: dict[tuple[str, str], dict[float, float]] = {
    # 115V Internal Non-Redundant
    ("standard", "115v-internal"): {0.20: 0.80, 0.50: 0.80, 1.00: 0.80},
    ("bronze", "115v-internal"): {0.20: 0.82, 0.50: 0.85, 1.00: 0.82},
    ("silver", "115v-internal"): {0.20: 0.85, 0.50: 0.88, 1.00: 0.85},
    ("gold", "115v-internal"): {0.20: 0.87, 0.50: 0.90, 1.00: 0.87},
    ("platinum", "115v-internal"): {0.20: 0.90, 0.50: 0.92, 1.00: 0.89},
    ("titanium", "115v-internal"): {0.10: 0.90, 0.20: 0.92, 0.50: 0.94, 1.00: 0.90},
    ("ruby", "115v-internal"): {0.05: 0.85, 0.10: 0.91, 0.20: 0.93, 0.50: 0.95, 1.00: 0.91},
    # 230V EU Internal Non-Redundant
    ("standard", "230v-internal"): {0.20: 0.82, 0.50: 0.85, 1.00: 0.82},
    ("bronze", "230v-internal"): {0.20: 0.85, 0.50: 0.88, 1.00: 0.85},
    ("silver", "230v-internal"): {0.20: 0.87, 0.50: 0.90, 1.00: 0.87},
    ("gold", "230v-internal"): {0.20: 0.90, 0.50: 0.92, 1.00: 0.89},
    ("platinum", "230v-internal"): {0.20: 0.92, 0.50: 0.94, 1.00: 0.90},
    ("titanium", "230v-internal"): {0.10: 0.90, 0.20: 0.93, 0.50: 0.95, 1.00: 0.91},
    ("ruby", "230v-internal"): {0.05: 0.85, 0.10: 0.91, 0.20: 0.94, 0.50: 0.96, 1.00: 0.92},
    # 230V, 277V Internal Redundant (no Standard row)
    ("bronze", "230v-redundant"): {0.20: 0.82, 0.50: 0.85, 1.00: 0.82},
    ("silver", "230v-redundant"): {0.20: 0.85, 0.50: 0.89, 1.00: 0.85},
    ("gold", "230v-redundant"): {0.20: 0.88, 0.50: 0.92, 1.00: 0.88},
    ("platinum", "230v-redundant"): {0.20: 0.90, 0.50: 0.94, 1.00: 0.91},
    ("titanium", "230v-redundant"): {0.10: 0.90, 0.20: 0.94, 0.50: 0.96, 1.00: 0.91},
    ("ruby", "230v-redundant"): {0.05: 0.90, 0.10: 0.91, 0.20: 0.95, 0.50: 0.965, 1.00: 0.92},
}

#: The 10 % figures the page prints for redundant supplies below Titanium and
#: calls "suggested": not a condition of the badge.
SUGGESTED: dict[tuple[str, str], dict[float, float]] = {
    ("bronze", "230v-redundant"): {0.10: 0.80},
    ("silver", "230v-redundant"): {0.10: 0.82},
    ("gold", "230v-redundant"): {0.10: 0.85},
    ("platinum", "230v-redundant"): {0.10: 0.88},
}


class SupplyCurve(NamedTuple):
    """A twin's supply: a grade, an input, and what the twin adds itself."""

    grade: str
    input: str
    #: (load fraction, efficiency) below the row's first certified load.
    light_load: tuple[tuple[float, float], ...] = ()
    light_load_source: str = ""
    light_load_estimated: bool = True
    #: (load fraction, efficiency) at certified loads where the twin models a
    #: supply better than its certificate; never below it.
    above_minimum: tuple[tuple[float, float], ...] = ()
    above_minimum_reason: str = ""


def certified(grade: str, input: str) -> dict[float, float]:
    """The row for a grade at an input. ``KeyError`` with the reason when the
    programme has none (there is no Standard grade for redundant supplies)."""
    try:
        return CERTIFIED[(grade, input)]
    except KeyError:
        raise KeyError(
            f"80 PLUS has no {grade!r} row at {input!r}; grades are {GRADES}, "
            f"inputs are {INPUTS}, and the redundant table has no Standard row"
        ) from None


def points(curve: SupplyCurve) -> list[tuple[float, float]]:
    """The curve as (load fraction, efficiency) points, lowest load first:
    the twin's light-load points, then the certified row, with any
    ``above_minimum`` figure in place of the minimum it beats."""
    row = certified(curve.grade, curve.input)
    first = min(row)
    loads = [x for x, _ in curve.light_load]
    if loads != sorted(set(loads)) or any(x < 0.0 or x >= first for x in loads):
        raise ValueError(
            f"light-load points must rise from 0 and stay below the first "
            f"certified load ({first:g}); got {loads}"
        )
    if curve.light_load and not curve.light_load_source.strip():
        raise ValueError("light-load points need a source, or the word 'estimate'")
    better = dict(curve.above_minimum)
    if better and not curve.above_minimum_reason.strip():
        raise ValueError("a figure above the certified minimum needs a reason")
    for x, y in better.items():
        if x not in row:
            raise ValueError(f"{x:g} is not a certified load for {curve.grade} at {curve.input}")
        if y < row[x]:
            raise ValueError(
                f"{y:g} at {x:g} load is below the {curve.grade} minimum {row[x]:g}; "
                f"a supply that misses its certificate is a different grade"
            )
    return list(curve.light_load) + [(x, better.get(x, row[x])) for x in sorted(row)]


def interpolate(pts: Sequence[tuple[float, float]], load_fraction: float) -> float:
    """Straight lines between the points, flat below the first and above the
    last. The arithmetic (``y0 + f * (y1 - y0)`` with ``f`` the fraction of
    the way along) is the physics apps' own, bit for bit."""
    if load_fraction <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if load_fraction <= x1:
            f = (load_fraction - x0) / (x1 - x0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


def efficiency(curve: SupplyCurve, load_fraction: float) -> float:
    """Efficiency (0 to 1) at a DC load given as a fraction of the rating."""
    return interpolate(points(curve), load_fraction)


def matching_rows(pts: Sequence[tuple[float, float]]) -> list[tuple[str, str]]:
    """Every (grade, input) whose 20, 50 and 100 % minimums equal the curve's
    points at those loads. More than one is common; none means the curve is
    no grade's certificate."""
    have = dict(pts)
    out = []
    for (grade, input), row in CERTIFIED.items():
        if all(have.get(x) == row[x] for x in (0.20, 0.50, 1.00)):
            out.append((grade, input))
    return out


def check_points(pts: Sequence[tuple[float, float]], grade: str, input: str,
                 above_minimum: Sequence[float] = ()) -> list[str]:
    """What is wrong with a typed curve that claims a grade, as sentences.

    Every certified load must be present and equal to the row, except loads
    named in ``above_minimum``, which must not be below it. Points at other
    loads are the twin's own and are not judged, except that a point under
    the row's first certified load which equals a *suggested* figure is
    fine too. An empty list means label and points agree."""
    row = certified(grade, input)
    have = dict(pts)
    wrong = []
    for x in sorted(row):
        if x not in have:
            wrong.append(f"no point at {x:.0%} load; {grade} at {input} certifies {row[x]:g} there")
        elif x in above_minimum:
            if have[x] < row[x]:
                wrong.append(f"{have[x]:g} at {x:.0%} load is below the {grade} minimum {row[x]:g}")
        elif have[x] != row[x]:
            wrong.append(
                f"{have[x]:g} at {x:.0%} load is not the {grade} minimum at {input}, {row[x]:g}"
                + (" (above it: say so in above_minimum, with a reason)"
                   if have[x] > row[x] else " (below it)")
            )
    for x in above_minimum:
        if x not in row:
            wrong.append(f"{x:g} is named above-minimum but is not a certified load")
    return wrong


def assert_supply_curve_certified(pts: Sequence[tuple[float, float]], grade: str, input: str,
                                  above_minimum: Sequence[float] = ()) -> None:
    """For a twin's test suite: its curve's certified points are the row's."""
    wrong = check_points(pts, grade, input, above_minimum)
    assert not wrong, f"{grade} at {input}: " + "; ".join(wrong)
