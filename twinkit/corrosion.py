"""Corrosion life of a circuit board from the air it sits in (DCI-288).

Three steps, each a small pure function:

1. **The board's own humidity.** Water vapour is conserved through a box, so
   its partial pressure at the board is the inlet's; the board is warmer, so
   its relative humidity is lower: ``RH_board = RH_in p_sat(T_in) /
   p_sat(T_board)``. A server that is switched off warms nothing, and its
   boards sit at the inlet's humidity.
2. **The rate relative to the coupon.** A metal coupon hung at the site for
   30 days measures the site's gas mix at the site's temperature and
   humidity. The board's rate is that measurement moved by
   ``g(T_board, RH_board) / g(T_site, RH_site)``, with ``g`` a humidity power
   law, a step at the humidity where settled dust goes wet, and an Arrhenius
   term (:class:`Law`).
3. **From rate to lifetime.** Damage adds linearly, the life of a population
   is lognormal, and the median is fixed by one calibration point
   (:class:`Calibration`).

**What is read and what is assumed.** :data:`SOURCES` names the pages. Read:
the Magnus constants and the steam-table rows they are checked against; the
ISA-71.04 copper classes; the 300 and 200 Å per month limits and the 60 %
humidity line, from ASHRAE TC 9.9's 2011 white paper. The same paper says the
corrosion rate of copper "is a strong function of relative humidity, while
the corrosion rate of silver has lesser dependence on humidity", so the two
metals carry different humidity exponents here. Every number in a
:class:`Law` and in a :class:`Calibration` is an estimate; a lifetime in
years from this module is illustrative, and the ratios between two sites or
two duty cycles are the result to quote.

Pure: no I/O, no clock, no randomness. It imports only ``math`` and
``typing``, so an engine may import it and still pass
``assert_engine_is_pure``.
"""

from __future__ import annotations

import math
from typing import Callable, NamedTuple

__all__ = [
    "SOURCES", "MAGNUS_A_HPA", "MAGNUS_B", "MAGNUS_C_C", "MAGNUS_RANGE_C",
    "p_sat_hpa", "vapour_pressure_hpa", "dew_point_c", "board_rh_pct",
    "Law", "LAWS", "SPEC_LAW", "g", "rate_ratio", "duty_ratio",
    "Calibration", "CALIBRATIONS", "median_years", "loss_fraction",
    "years_to_loss", "normal_cdf", "normal_quantile",
    "COPPER_CLASS_LIMITS", "SILVER_CLASS_LIMITS", "CLASS_NAMES",
    "metal_class", "isa_class", "sensitivities", "DAYS_PER_MONTH",
]

SOURCES = {
    "magnus": (
        "https://en.wikipedia.org/wiki/Dew_point",
        "read 2026-12-19: the Sonntag 1990 constant set, a = 6.112 mbar, "
        "b = 17.62, c = 243.12 °C, for -45 to 60 °C",
    ),
    "steam_table": (
        "https://en.wikipedia.org/wiki/Vapour_pressure_of_water",
        "read 2026-12-19: the Lide table's rows 0 °C 0.6113 kPa, 20 °C 2.3388, "
        "35 °C 5.6267, 50 °C 12.344",
    ),
    "ashrae_2011": (
        "https://www.ashrae.org/File%20Library/Technical%20Resources/Publication%20Errata%20and%20Updates/2011-Gaseous-and-Particulate-Guidelines.pdf",
        "read 2026-12-19 (PDF text): Table 2, ISA-71.04-1985 copper reactivity "
        "G1 below 300, G2 300 to 1000, G3 1000 to 2000, GX above 2000 Å/month; "
        "silver below 200 Å/month recommended; relative humidity below 60 %; "
        "copper's rate a strong function of humidity, silver's less so",
    ),
}

KELVIN = 273.15
BOLTZMANN_EV_K = 8.617333e-5
DAYS_PER_MONTH = 30.0  # a coupon's month is 30 days

# --- Humidity ---------------------------------------------------------------

MAGNUS_A_HPA = 6.112
MAGNUS_B = 17.62
MAGNUS_C_C = 243.12
MAGNUS_RANGE_C = (-45.0, 60.0)


def p_sat_hpa(t_c: float) -> float:
    """Saturation vapour pressure over water, hPa (Magnus, Sonntag's
    constants). Within 0.2 % of the steam table from 0 to 50 °C."""
    return MAGNUS_A_HPA * math.exp(MAGNUS_B * t_c / (MAGNUS_C_C + t_c))


def vapour_pressure_hpa(t_c: float, rh_pct: float) -> float:
    """Partial pressure of water vapour in air at ``t_c`` and ``rh_pct``."""
    return p_sat_hpa(t_c) * rh_pct / 100.0


def dew_point_c(t_c: float, rh_pct: float) -> float | None:
    """The temperature at which this air is saturated; None for dry air."""
    if rh_pct <= 0:
        return None
    gamma = math.log(rh_pct / 100.0) + MAGNUS_B * t_c / (MAGNUS_C_C + t_c)
    return MAGNUS_C_C * gamma / (MAGNUS_B - gamma)


def board_rh_pct(inlet_c: float, rh_pct: float, board_c: float) -> float:
    """Relative humidity of the inlet's air once it is at the board's
    temperature. Above 100 means the surface is below the dew point and
    water condenses on it; the value is returned uncapped so a caller can
    tell."""
    return vapour_pressure_hpa(inlet_c, rh_pct) / p_sat_hpa(board_c) * 100.0


# --- Rate relative to the coupon -------------------------------------------

class Law(NamedTuple):
    """How one metal's corrosion rate moves with humidity and temperature.
    Every field is an estimate."""

    n: float        # exponent of the humidity power law, (h / 50)^n
    beta: float     # height of the step where settled dust goes wet
    h_d: float      # relative humidity of that step, %
    w: float        # width of the step, percentage points
    ea_ev: float    # activation energy, eV


#: The law of the catalog item (DCI-288): one metal, cubic in humidity.
SPEC_LAW = Law(n=3.0, beta=10.0, h_d=60.0, w=3.0, ea_ev=0.3)

#: Copper keeps the item's cubic law. Silver's exponent is 1: the paper read
#: says only that silver depends less on humidity than copper, so the size
#: of the difference is this module's estimate.
LAWS: dict[str, Law] = {
    "copper": SPEC_LAW,
    "silver": SPEC_LAW._replace(n=1.0),
}


def g(t_c: float, rh_pct: float, law: Law = SPEC_LAW) -> float:
    """Relative corrosion rate at a temperature and humidity; 1 at 25 °C and
    50 % but for the step's small tail there."""
    h = max(0.0, min(100.0, rh_pct))
    step = 1.0 + law.beta / (1.0 + math.exp(-(h - law.h_d) / law.w))
    arrhenius = math.exp(
        -law.ea_ev / BOLTZMANN_EV_K * (1.0 / (t_c + KELVIN) - 1.0 / (25.0 + KELVIN))
    )
    return (h / 50.0) ** law.n * step * arrhenius


def rate_ratio(site_c: float, site_rh_pct: float, board_c: float,
               law: Law = SPEC_LAW) -> float:
    """The board's rate over the coupon's, for a board at ``board_c`` in air
    that entered at the coupon's own conditions."""
    base = g(site_c, site_rh_pct, law)
    if base <= 0:
        return 0.0
    return g(board_c, board_rh_pct(site_c, site_rh_pct, board_c), law) / base


def duty_ratio(on_ratio: float, powered_fraction: float, off_ratio: float = 1.0) -> float:
    """Rate over the coupon's for a server powered a fraction of the time.
    Switched off, the board is at the coupon's conditions (ratio 1)."""
    u = max(0.0, min(1.0, powered_fraction))
    return u * on_ratio + (1.0 - u) * off_ratio


# --- From rate to lifetime -------------------------------------------------

def normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def normal_quantile(p: float) -> float:
    """Inverse of :func:`normal_cdf`, by bisection."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be strictly between 0 and 1")
    lo, hi = -40.0, 40.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if normal_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


class Calibration(NamedTuple):
    """One point that fixes the median: a board corroding at ``limit_rate``
    loses ``loss`` of its population in ``years``. A modelling choice, not a
    measurement."""

    limit_rate: float     # Å per 30 days
    loss: float = 0.001   # fraction
    years: float = 5.0
    sigma: float = 0.8    # lognormal scatter of life

    @property
    def median_at_limit(self) -> float:
        return self.years * math.exp(-self.sigma * normal_quantile(self.loss))


#: Each metal calibrated at its own G1 limit: 0.1 % lost in five years there.
CALIBRATIONS: dict[str, Calibration] = {
    "copper": Calibration(limit_rate=300.0),
    "silver": Calibration(limit_rate=200.0),
}


def median_years(rate: float, cal: Calibration) -> float:
    """Median life at a board rate in Å per 30 days; infinite at zero."""
    if rate <= 0:
        return math.inf
    return cal.median_at_limit * cal.limit_rate / rate


def loss_fraction(years: float, median: float, sigma: float = 0.8) -> float:
    """Share of boards lost by ``years`` for a lognormal life."""
    if years <= 0 or math.isinf(median):
        return 0.0
    return normal_cdf(math.log(years / median) / sigma)


def years_to_loss(fraction: float, median: float, sigma: float = 0.8) -> float:
    """Years until ``fraction`` of boards are lost."""
    if math.isinf(median):
        return math.inf
    return median * math.exp(sigma * normal_quantile(fraction))


# --- ISA-71.04 severity classes --------------------------------------------

CLASS_NAMES = ("G1", "G2", "G3", "GX")
#: Upper bounds of G1, G2 and G3 for copper, Å per month: ISA-71.04-1985 as
#: tabulated in the ASHRAE paper (read).
COPPER_CLASS_LIMITS = (300.0, 1000.0, 2000.0)
#: Silver: the 200 is the paper's recommendation (read). The 1000 and 2000
#: are the copper bounds standing in; ISA-71.04-2013, which added silver
#: classes, was not read.
SILVER_CLASS_LIMITS = (200.0, 1000.0, 2000.0)


def metal_class(rate: float, limits: tuple[float, float, float]) -> str:
    for name, limit in zip(CLASS_NAMES, limits):
        if rate < limit:
            return name
    return CLASS_NAMES[-1]


def isa_class(copper_rate: float, silver_rate: float) -> str:
    """The worse of the two coupons' classes."""
    c = CLASS_NAMES.index(metal_class(copper_rate, COPPER_CLASS_LIMITS))
    s = CLASS_NAMES.index(metal_class(silver_rate, SILVER_CLASS_LIMITS))
    return CLASS_NAMES[max(c, s)]


# --- Which guess an answer leans on ----------------------------------------

def sensitivities(result: Callable[[Law], float], law: Law,
                  rel_step: float = 0.02) -> dict[str, float]:
    """d ln(result) / d ln(constant) for each field of a law, by central
    difference: 1 means a 1 % change in the constant moves the result 1 %."""
    out = {}
    for name in law._fields:
        value = getattr(law, name)
        up = result(law._replace(**{name: value * (1.0 + rel_step)}))
        down = result(law._replace(**{name: value * (1.0 - rel_step)}))
        if up <= 0 or down <= 0:
            out[name] = 0.0
            continue
        out[name] = (math.log(up) - math.log(down)) / (
            math.log(1.0 + rel_step) - math.log(1.0 - rel_step))
    return out
