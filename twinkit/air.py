"""One air property table, for twins that lose heat to a room.

``twinkit.fluids`` holds the coolant tables; this holds dry air at one
atmosphere, for natural-convection and forced-convection estimates (DCI-403):

    from twinkit import air

    air.nu(35.0)       # kinematic viscosity, m²/s
    air.k(35.0)        # thermal conductivity, W/(m·K)
    air.pr(35.0)       # Prandtl number
    air.beta(35.0)     # 1/K, ideal gas: 1 / (t + 273.15)

Rules, the same as ``twinkit.fluids``:

* **A row is here only if its source was opened.** :data:`DRY_AIR` names the
  page, the date and what was found while reading it.
* **No extrapolation.** Every function raises ``ValueError`` outside the rows
  that were read (250 to 400 K, which is -23.15 to 126.85 °C).
* **The value at a row's temperature is the row.** Between rows the value is
  on the straight line joining the two neighbours. The columns are smooth and
  the rows 25 K apart: against Sutherland's viscosity law over ideal-gas
  density the printed ν column is within 0.1 % at every row, and the chord
  between rows is within 0.3 % of that curve.
* **Units are fixed and declared** in :data:`UNITS`.

The page prints temperature in kelvin and says "°C = K - 273"; this module
converts with 273.15.

**Density (DCI-320).** The second half of the module is the air a fan moves:

    air.p_atm_kpa(2500.0)            # 74.68 kPa, standard atmosphere
    air.density(2500.0, 35.0)        # 0.844 kg/m³ at that site, 35 °C inlet
    air.density_ratio(0.0, 55.0)     # 0.896: against dry air at sea level, 20 °C

It is the ideal gas law at the site's standard pressure and the inlet's own
temperature, ``ρ = p_atm(h) / (R_air · T_inlet)``. A server's inlet is held
at the room's temperature, so at a fixed inlet density follows *pressure*:
down 11.3 % at 1,000 m and 26.3 % at 2,500 m. The "9 % per 1,000 m" rule
several twins carry is close to the standard atmosphere's own density, which
also lets the outside air get colder with height, and gives 9 % and 22.5 %.
:data:`STANDARD_ATMOSPHERE` names the pages the formula and the constants
were read from. Altitude is range-checked (-500 to 11,000 m, the troposphere
the formula is for); nothing is extrapolated.

Humidity is left out. Water vapour is lighter than dry air, so moist air is
less dense: by ``p_v (1 - R_d / R_v) / p``, which is 0.7 % at 25 °C and 60 %
relative humidity and 1.3 % at 35 °C and 60 % (vapour pressure from the
Magnus formula; ``twinkit/tests/test_air.py`` recomputes both).

Pure: no I/O, no clock, no randomness. It imports only ``typing``, so an
engine may import it and still pass ``assert_engine_is_pure``.
"""

from __future__ import annotations

from typing import Callable, NamedTuple

__all__ = [
    "Row", "Gas", "DRY_AIR", "UNITS", "KELVIN", "t_range", "nu", "k", "pr", "beta",
    "Atmosphere", "STANDARD_ATMOSPHERE", "ATMOSPHERE_UNITS", "R_AIR", "CP_AIR",
    "P0_KPA", "REFERENCE_INLET_C", "ALTITUDE_RANGE_M",
    "p_atm_kpa", "pressure_ratio", "density", "density_ratio",
    "CONSTANT_DENSITY", "CONSTANT_LAPSE_PER_KM", "constant_density",
]

KELVIN = 273.15

#: The unit of every number this module takes or returns, in the syntax
#: ``twinkit.units.parse`` reads.
UNITS = {
    "t_c": "°C",
    "nu": "m²/s",
    "k": "W/(m·K)",
    "pr": "1",
    "beta": "1/K",
}


class Row(NamedTuple):
    """One printed row, in the page's own units."""

    t_k: float
    #: Kinematic viscosity as printed, in 10⁻⁵ m²/s.
    nu_1e5: float
    #: Thermal conductivity as printed, in 10⁻⁵ kW/(m·K), which is
    #: 10⁻² W/(m·K).
    k_1e2: float
    pr: float


class Gas(NamedTuple):
    name: str
    basis: str
    source: str
    url: str
    read: str
    note: str
    rows: tuple[Row, ...]


#: Dry air at one atmosphere: the seven rows from 250 to 400 K.
DRY_AIR = Gas(
    name="Dry air",
    basis="dry air at 1 atm",
    source="The Engineering ToolBox, 'Dry Air - Thermodynamic and Physical "
           "Properties', table of the same name: temperature (K), kinematic "
           "viscosity (10⁻⁵ m²/s), thermal conductivity (10⁻⁵ kW/(m·K)) and "
           "Prandtl number columns",
    url="https://www.engineeringtoolbox.com/dry-air-properties-d_973.html",
    read="page fetched and the table read on 2026-12-17",
    note="The page names no underlying reference for the table. Kinematic "
         "viscosity and density carry the footnote 'At pressure 1 atm'. The "
         "conductivity column is headed 10⁻⁵ kW/(m·K), so a printed 2.624 is "
         "0.02624 W/(m·K). Rows from 250 to 400 K were read; the page's table "
         "runs from 175 to 1900 K.",
    rows=(
        Row(250.0, 1.132, 2.227, 0.720),
        Row(275.0, 1.343, 2.428, 0.713),
        Row(300.0, 1.568, 2.624, 0.707),
        Row(325.0, 1.807, 2.816, 0.701),
        Row(350.0, 2.056, 3.003, 0.697),
        Row(375.0, 2.317, 3.186, 0.692),
        Row(400.0, 2.591, 3.365, 0.688),
    ),
)


def t_range(gas: Gas = DRY_AIR) -> tuple[float, float]:
    """The lowest and highest temperature (°C) the table has a row for."""
    return gas.rows[0].t_k - KELVIN, gas.rows[-1].t_k - KELVIN


def _between(t_c: float, pick: Callable[[Row], float], gas: Gas) -> float:
    t_k = t_c + KELVIN
    rows = gas.rows
    # 250 K is -23.15 °C, and -23.15 + 273.15 is not 250 in floating point.
    for end in (rows[0].t_k, rows[-1].t_k):
        if abs(t_k - end) < 1e-9:
            t_k = end
    if not rows[0].t_k <= t_k <= rows[-1].t_k:
        lo, hi = t_range(gas)
        raise ValueError(
            f"{gas.name}: {t_c} °C is outside the table's range "
            f"({lo:g} to {hi:g} °C); the table is not extrapolated"
        )
    for lo_row, hi_row in zip(rows, rows[1:]):
        if t_k <= hi_row.t_k:
            if t_k == lo_row.t_k:
                return pick(lo_row)
            if t_k == hi_row.t_k:
                return pick(hi_row)
            w = (t_k - lo_row.t_k) / (hi_row.t_k - lo_row.t_k)
            return pick(lo_row) + w * (pick(hi_row) - pick(lo_row))
    raise AssertionError("unreachable: the range was checked")


def nu(t_c: float, gas: Gas = DRY_AIR) -> float:
    """Kinematic viscosity, m²/s, at ``t_c`` °C."""
    return _between(t_c, lambda r: r.nu_1e5, gas) * 1e-5


def k(t_c: float, gas: Gas = DRY_AIR) -> float:
    """Thermal conductivity, W/(m·K), at ``t_c`` °C."""
    return _between(t_c, lambda r: r.k_1e2, gas) * 1e-2


def pr(t_c: float, gas: Gas = DRY_AIR) -> float:
    """Prandtl number at ``t_c`` °C."""
    return _between(t_c, lambda r: r.pr, gas)


def beta(t_c: float, gas: Gas = DRY_AIR) -> float:
    """Volumetric expansion, 1/K, of an ideal gas: 1 / T. Not from the table;
    range-checked against it so a caller cannot use it where ν is refused."""
    _between(t_c, lambda r: r.pr, gas)
    return 1.0 / (t_c + KELVIN)


# --- density: the standard atmosphere and the ideal gas law (DCI-320) --------

class Atmosphere(NamedTuple):
    name: str
    formula: str
    source: str
    url: str
    cross_check: str
    cross_check_url: str
    gas_constant_source: str
    gas_constant_url: str
    read: str
    note: str


#: Where the pressure formula and the gas constant were read.
STANDARD_ATMOSPHERE = Atmosphere(
    name="U.S. Standard Atmosphere, 1976, troposphere",
    formula="p = 101325 (1 - 2.25577e-5 h) ^ 5.25588 Pa, h in metres",
    source="The Engineering ToolBox, 'Atmospheric Pressure vs. Elevation above "
           "Sea Level', equation (1)",
    url="https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html",
    cross_check="Wikipedia, 'Barometric formula', table of layers, row b = 0: "
                "101 325 Pa, 288.15 K, -6.5 K/km and the exponent -5.25588 "
                "'in accordance with the U.S. Standard Atmosphere, 1976'. "
                "0.0065 / 288.15 is 2.25577e-5, the page's coefficient",
    cross_check_url="https://en.wikipedia.org/wiki/Barometric_formula",
    gas_constant_source="Wikipedia, 'Density of air': the specific gas constant "
                        "for dry air 'approximately 287.0500676' J/(kg·K), and "
                        "'At 20 °C and 101.325 kPa, dry air has a density of "
                        "1.2041 kg/m3'",
    gas_constant_url="https://en.wikipedia.org/wiki/Density_of_air",
    read="all three pages fetched and read on 2026-12-19",
    note="The 1976 standard itself (NOAA-S/T 76-1562) was not opened; the "
         "formula is as two pages that cite it print it. The same Wikipedia "
         "article also quotes 287.058 J/(kg·K) in its humid-air section; the "
         "two differ by 3 parts in 100,000. CP_AIR is not from a page read "
         "for this module: 1005 J/(kg·K) is the room-temperature value the "
         "air-cooled twins already carry.",
)

#: Dry air's specific gas constant, J/(kg·K).
R_AIR = 287.05
#: Dry air's specific heat at constant pressure near room temperature,
#: J/(kg·K). The value the twins already use; see STANDARD_ATMOSPHERE.note.
CP_AIR = 1005.0
#: Standard sea-level pressure, kPa.
P0_KPA = 101.325
#: The inlet temperature ``density_ratio`` is taken against, °C. Dry air at
#: sea level and 20 °C is 1.2041 kg/m³: the twins' constant 1.2, to 0.34 %.
REFERENCE_INLET_C = 20.0
#: The altitudes the formula is used for, metres: the troposphere, and down
#: to the Dead Sea shore.
ALTITUDE_RANGE_M = (-500.0, 11000.0)

#: The density the air-cooled twins were built on, kg/m³: one sea-level,
#: room-temperature figure for every inlet (the catalog item's "constant"
#: mode, DCI-320). Kept here, once, so a twin names it instead of typing it;
#: it is 0.34 % under ``density(0, 20)`` and drifts from the truth with the
#: inlet's temperature and the site's pressure. Switching a twin to
#: ``density()`` changes the numbers it serves and is the owner's call.
CONSTANT_DENSITY = 1.2
#: The "9 % per 1,000 m" rule some of those twins apply to it, a fraction per
#: 1,000 m. It is close to the standard atmosphere's own density, which also
#: cools with height; at a held inlet temperature density follows pressure,
#: which falls faster (11.3 % at 1,000 m, 26.3 % at 2,500 m).
CONSTANT_LAPSE_PER_KM = 0.09

_LAPSE_OVER_T0_PER_M = 2.25577e-5
_PRESSURE_EXPONENT = 5.25588

#: Units of the density half of the module (``UNITS`` is the property table's).
ATMOSPHERE_UNITS = {
    "altitude_m": "m",
    "inlet_c": "°C",
    "p_atm_kpa": "kPa",
    "density": "kg/m³",
    "density_ratio": "1",
    "R_AIR": "J/(kg·K)",
    "CP_AIR": "J/(kg·K)",
    "CONSTANT_DENSITY": "kg/m³",
    "CONSTANT_LAPSE_PER_KM": "1/km",
}


def pressure_ratio(altitude_m: float = 0.0) -> float:
    """Standard pressure at ``altitude_m`` over standard sea-level pressure."""
    lo, hi = ALTITUDE_RANGE_M
    if not lo <= altitude_m <= hi:
        raise ValueError(
            f"standard atmosphere: {altitude_m} m is outside the troposphere "
            f"formula's range ({lo:g} to {hi:g} m); the formula is not extrapolated"
        )
    return (1.0 - _LAPSE_OVER_T0_PER_M * altitude_m) ** _PRESSURE_EXPONENT


def p_atm_kpa(altitude_m: float = 0.0) -> float:
    """1976 standard atmosphere, troposphere: pressure in kPa at ``altitude_m``."""
    return P0_KPA * pressure_ratio(altitude_m)


def density(altitude_m: float = 0.0, inlet_c: float = REFERENCE_INLET_C) -> float:
    """Dry air, kg/m³, at the site's standard pressure and the inlet's
    temperature: ``p_atm(h) / (R_air · T)``. The inlet temperature is the
    room's, not the standard atmosphere's at that height."""
    t_k = inlet_c + KELVIN
    if t_k <= 0.0:
        raise ValueError(f"inlet {inlet_c} °C is at or below absolute zero")
    return p_atm_kpa(altitude_m) * 1000.0 / (R_AIR * t_k)


def density_ratio(altitude_m: float, inlet_c: float) -> float:
    """``density(altitude, inlet) / density(0, 20)``: the factor a twin that
    was built on one sea-level, room-temperature density applies to it."""
    return density(altitude_m, inlet_c) / density(0.0, REFERENCE_INLET_C)


def constant_density(altitude_m: float = 0.0) -> float:
    """The constant mode with its altitude rule: ``CONSTANT_DENSITY × (1 −
    CONSTANT_LAPSE_PER_KM × h / 1000)``, the arithmetic R760Thermal and
    PhysicsXR were built on, written the way they write it so a twin that
    calls it serves the same numbers bit for bit."""
    return CONSTANT_DENSITY * (1.0 - CONSTANT_LAPSE_PER_KM * altitude_m / 1000.0)
