"""One coolant property table for every liquid-cooled twin.

Six twins move heat into a propylene-glycol coolant. Until December 2026 each
wrote its own density and specific heat, four different pairs in all, none
from a table. This module holds the tables that were opened and read, and the
twins read them:

    from twinkit import fluids

    rho = fluids.rho(fluids.DOWFROST_30V, 40.0)      # 1019.56 kg/m³
    cp = fluids.cp(fluids.DOWFROST_30V, 40.0)        # 3.903 kJ/(kg·K)
    fluids.rho_cp(fluids.DOWFROST_30V, 40.0)         # 3979.3 kJ/(m³·K)
    fluids.beta(fluids.DOWFROST_30V, 40.0)           # 5.4e-4 1/K

Rules:

* **A row is in a table only if its source was opened.** Each :class:`Fluid`
  names the document, the copy that was read, the date and the caveats found
  while reading. No row is typed from memory.
* **No twin extrapolates.** Every function raises ``ValueError`` outside the
  table's own temperature range.
* **Interpolation passes through every row.** The value at a row's
  temperature is the row, exactly, so a twin that reads the table at a row
  temperature quotes Dow's printed figure and nothing derived from it.
  Between rows the curve is the one polynomial through all of the table's
  rows (a quadratic for a three-row table, a quartic for five). Viscosity is
  interpolated in its logarithm, because it falls tenfold over the range,
  and so meets its rows to rounding and not bit for bit.
* **Units are fixed and declared** in :data:`UNITS`, in the repo's unit
  syntax; ``twinkit/tests/test_fluids.py`` parses each with
  ``twinkit.units`` and checks the products.

Every liquid-cooled twin reads a table. :data:`ESTIMATES` is where a figure
a twin is calibrated on, with no table behind it, would go, labelled, with
what the table says beside it; it is empty. PhysicsCDU, the last twin on an
estimate (1.04 kg/L and 3.8 kJ/(kg·K)), moved to Dow's table in December
2026 and reads it every tick at the coolant's temperature.

What is not here: a 25 % table. The twins call their coolant "PG25". The
table opened is Dow's for 30 % propylene glycol by volume, which is the
nearest one found, and a twin that reads it says so. PG25 has a slightly
lower density and a slightly higher specific heat than these rows. A second
search on 2026-12-10 found no 25 % table to read: Dow's DOWFROST data sheet
tabulates 30, 40 and 50 % only; Dow's page for DOWFROST LC 25 (the 25 %
data-centre product) gives no density or specific heat and puts its
engineering guide behind a request form; a distributor's LC 25 page
(krayden.com/products/dowfrost-lc-25) gives single figures that disagree
with each other (specific heat 4.13 kJ/(kg·K) at 50 °C in one place and
3.94 with no temperature in another, specific gravity 1.030-1.036 at
25 °C), which is not a table; and Engineering ToolBox's propylene-glycol
density table has 20 % and 30 % rows by mass and no 25 %.

Pure: no I/O, no clock, no randomness (AST-checked in
``twinkit/tests/test_fluids.py``). It imports only ``math`` and ``typing``, so an engine
may import it and still pass ``assert_engine_is_pure``.
"""

from __future__ import annotations

import math
from typing import Callable, NamedTuple, Optional

__all__ = [
    "Row",
    "Fluid",
    "Estimate",
    "DOWFROST_30V",
    "WATER",
    "FLUIDS",
    "ESTIMATES",
    "UNITS",
    "t_range",
    "rho",
    "cp",
    "rho_cp",
    "beta",
    "mu",
    "conductivity",
]

#: The unit of every number this module takes or returns, in the syntax
#: ``twinkit.units.parse`` reads.
UNITS = {
    "t_c": "°C",
    "rho": "kg/m³",
    "cp": "kJ/(kg·K)",
    "rho_cp": "kJ/(m³·K)",
    "beta": "1/K",
    "mu": "mPa·s",
    "conductivity": "W/(m·K)",
}


class Row(NamedTuple):
    """One printed row of a property table."""

    t_c: float
    rho_kg_m3: float
    cp_kj_kg_k: float
    mu_mpa_s: Optional[float] = None
    k_w_m_k: Optional[float] = None


class Fluid(NamedTuple):
    """A fluid and the table its properties were read from."""

    name: str
    #: What the fluid is, in the source's own terms.
    basis: str
    #: The document: publisher, title, form number, page, table.
    source: str
    #: The copy that was opened.
    url: str
    #: How and when it was read.
    read: str
    #: What the reader should know before trusting a row.
    note: str
    rows: tuple[Row, ...]


#: Dow's table for 30 % propylene glycol by volume. All five printed rows.
DOWFROST_30V = Fluid(
    name="DOWFROST 30 % by volume",
    basis="DOWFROST heat transfer fluid (inhibited propylene glycol) at "
          "30 % propylene glycol by volume in water",
    source="Dow, Technical Data Sheet, DOWFROST Heat Transfer Fluid, Form "
           "No. 180-01314-1019, page 3 of 5, table 'Saturation Properties "
           "of DOWFROST Heat Transfer Fluid at 30% Propylene Glycol "
           "Concentration by Volume'",
    url="https://cdn.shopify.com/s/files/1/0299/3356/8138/files/"
        "DOWFROST_Inhibited_Food_Grade_Propylene_Glycol_Heat_Transfer_Fluid_"
        "Technical_Data_Sheet.pdf",
    read="PDF opened and the table read on 2026-12-10, from a distributor's "
         "copy of Dow's sheet; Dow's own document centre was not reached",
    note="Typical properties, not specifications (the sheet's own words). "
         "The table's first row is printed '-10 (50)': 50 °F is 10 °C and "
         "the 40 % and 50 % tables on the next page print '10 (50)', so it "
         "is read as 10 °C. The same row's lb/ft³ figure (65.75) does not "
         "match its kg/m³ figure; the SI columns are the ones used. This is "
         "a 30 % table: the twins' coolant is called PG25, for which no "
         "table was opened.",
    rows=(
        Row(10.0, 1033.71, 3.821, 4.5068, 0.4344),
        Row(40.0, 1019.56, 3.903, 1.6295, 0.4622),
        Row(65.0, 1004.26, 3.972, 0.9144, 0.4771),
        Row(90.0, 985.77, 4.041, 0.6040, 0.4846),
        Row(120.0, 959.35, 4.123, 0.4246, 0.4838),
    ),
)

#: Liquid water at one atmosphere. Five of the rows NIST serves.
WATER = Fluid(
    name="Water",
    basis="pure liquid water at 0.101325 MPa",
    source="NIST Chemistry WebBook, SRD 69, Thermophysical Properties of "
           "Fluid Systems: isobaric properties for water at 0.101325 MPa, "
           "10 to 120 °C in 5 K steps (density, Cp and viscosity columns)",
    url="https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on"
        "&ID=C7732185&Type=IsoBar&Digits=5&P=0.101325&THigh=120&TLow=10"
        "&TInc=5&RefState=DEF&TUnit=C&PUnit=MPa&DUnit=kg%2Fm3&HUnit=kJ%2Fkg"
        "&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm",
    read="data page fetched and read on 2026-12-10",
    note="Rows at 10, 25, 40, 65 and 90 °C of the page's liquid rows; the "
         "others are used in the tests to check the interpolation. Thermal "
         "conductivity was not read.",
    rows=(
        Row(10.0, 999.70, 4.1952, 1.3059),
        Row(25.0, 997.05, 4.1813, 0.89002),
        Row(40.0, 992.22, 4.1794, 0.65273),
        Row(65.0, 980.55, 4.1873, 0.43290),
        Row(90.0, 965.31, 4.2052, 0.31418),
    ),
)

#: Every table in the module, for the tests and the audit.
FLUIDS = (DOWFROST_30V, WATER)


class Estimate(NamedTuple):
    """A pair of figures a twin was calibrated on, with no table behind it.

    It is here so that the figure has one home and a label, and so that
    nothing mistakes it for a row: an ``Estimate`` has no source, no
    temperature and no interpolation, and the functions below do not take
    one. A twin on an estimate reads the two attributes. Moving that twin to
    a table is a recalibration of the twin, not an edit here."""

    name: str
    #: What the twin calls the coolant.
    basis: str
    rho_kg_m3: float
    cp_kj_kg_k: float
    #: Why it is still an estimate, and how it compares with a table.
    note: str


#: Every labelled estimate, for the tests and the audit.
#: Empty: every twin now reads a table.
ESTIMATES: tuple[Estimate, ...] = ()


def t_range(fluid: Fluid) -> tuple[float, float]:
    """The lowest and highest temperature (°C) the table has a row for."""
    return fluid.rows[0].t_c, fluid.rows[-1].t_c


def _check(fluid: Fluid, t_c: float) -> None:
    lo, hi = t_range(fluid)
    if not lo <= t_c <= hi:
        raise ValueError(
            f"{fluid.name}: {t_c} °C is outside the table's range "
            f"({lo:g} to {hi:g} °C); the table is not extrapolated"
        )


def _column(fluid: Fluid, pick: Callable[[Row], Optional[float]],
            what: str) -> tuple[list[float], list[float]]:
    xs: list[float] = []
    ys: list[float] = []
    for row in fluid.rows:
        value = pick(row)
        if value is None:
            raise ValueError(f"{fluid.name}: the table read has no {what}")
        xs.append(row.t_c)
        ys.append(value)
    return xs, ys


def _lagrange(xs: list[float], ys: list[float], t: float) -> float:
    """The polynomial through every (x, y), at t. Exact at each x."""
    total = 0.0
    for i, xi in enumerate(xs):
        term = ys[i]
        for j, xj in enumerate(xs):
            if j != i:
                term *= (t - xj) / (xi - xj)
        total += term
    return total


def _lagrange_slope(xs: list[float], ys: list[float], t: float) -> float:
    """d/dt of the same polynomial, at t."""
    total = 0.0
    for i, xi in enumerate(xs):
        inner = 0.0
        for k, xk in enumerate(xs):
            if k == i:
                continue
            term = 1.0 / (xi - xk)
            for j, xj in enumerate(xs):
                if j != i and j != k:
                    term *= (t - xj) / (xi - xj)
            inner += term
        total += ys[i] * inner
    return total


def rho(fluid: Fluid, t_c: float) -> float:
    """Density, kg/m³, at ``t_c`` °C."""
    _check(fluid, t_c)
    xs, ys = _column(fluid, lambda r: r.rho_kg_m3, "density")
    return _lagrange(xs, ys, t_c)


def cp(fluid: Fluid, t_c: float) -> float:
    """Specific heat, kJ/(kg·K), at ``t_c`` °C."""
    _check(fluid, t_c)
    xs, ys = _column(fluid, lambda r: r.cp_kj_kg_k, "specific heat")
    return _lagrange(xs, ys, t_c)


def rho_cp(fluid: Fluid, t_c: float) -> float:
    """Heat capacity per volume, kJ/(m³·K), at ``t_c`` °C. Divide by 1000 for
    kJ/(L·K); divide by 60 for W per L/min per kelvin."""
    return rho(fluid, t_c) * cp(fluid, t_c)


def beta(fluid: Fluid, t_c: float) -> float:
    """Volumetric thermal expansion, 1/K, at ``t_c`` °C: −(dρ/dT)/ρ of the
    interpolated density."""
    _check(fluid, t_c)
    xs, ys = _column(fluid, lambda r: r.rho_kg_m3, "density")
    return -_lagrange_slope(xs, ys, t_c) / _lagrange(xs, ys, t_c)


def mu(fluid: Fluid, t_c: float) -> float:
    """Dynamic viscosity, mPa·s, at ``t_c`` °C. Raises ``ValueError`` if the
    table read has no viscosity column."""
    _check(fluid, t_c)
    xs, ys = _column(fluid, lambda r: r.mu_mpa_s, "viscosity")
    return math.exp(_lagrange(xs, [math.log(y) for y in ys], t_c))


def conductivity(fluid: Fluid, t_c: float) -> float:
    """Thermal conductivity, W/(m·K), at ``t_c`` °C. Raises ``ValueError`` if
    the table read has no conductivity column."""
    _check(fluid, t_c)
    xs, ys = _column(fluid, lambda r: r.k_w_m_k, "thermal conductivity")
    return _lagrange(xs, ys, t_c)
