"""Holdover: how long the sled may keep its sectors on air after it loses its
time source (DCI-144). Pure arithmetic, no IO, nothing random.

The sled's time error after the source is lost grows as

    x(t) = x0 + y * t + a * t**2 / 2,    y = y0 + y_T

where x0 is the time error at the moment of loss, y0 the residual fractional
frequency offset, y_T the offset a temperature change adds (a constant here:
the change is taken as already settled), and a the oscillator's aging rate
per second. The sectors may stay on air while |x(t)| stays inside the budget
B; the holdover time is the first t with x(t) = B:

    t_hold = (-y + sqrt(y**2 + 2 a (B - x0))) / a,   or (B - x0) / y when a = 0.

When SyncE survives (the PTP path failed, the physical layer did not), the
sled keeps the network's frequency: y0 becomes the network's residual and the
oscillator's aging no longer accumulates, so a = 0 and the temperature term is
held by the frequency loop too.

What is sourced and what is not.

* **B = 1.5 us** is ITU-T G.8271's accuracy level 4 (the class for LTE-TDD
  and NR TDD), read from Calnex's public one-page summary of G.8271; the
  Recommendation itself was not opened. 3GPP specifies 3 us between the frame
  timing of neighbouring cells (TS 38.133), which is +/-1.5 us each against a
  common reference; read in Ericsson's Technology Review article, not in the
  3GPP document. Both are labelled as secondary readings.
* **The 4 h and 8 h ratings** are from a reseller's copy of Dell's technical
  guide (ServNet UK): an optional Microchip PLL module "with a 4- or 8-hour
  OCXO", not available at initial launch.
* **Every oscillator figure and x0 is an estimate**, chosen inside a stated
  range; none is a Microchip or Dell figure. The lesson is the shape
  (minutes, hours, weeks), which survives an order of magnitude either way.
* **The backwards read of the ratings** (the largest residual offset a 4 h or
  8 h rating allows) is an inference from this model, not a vendor figure.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

SECONDS_PER_DAY = 86_400
SECONDS_PER_HOUR = 3_600

#: Time-error budget to a common reference at the radio interface: ITU-T
#: G.8271 accuracy level 4 (Calnex's summary of the Recommendation).
TDD_BUDGET_S = 1.5e-6
#: 3GPP's limit between neighbouring TDD cells (TS 38.133, via Ericsson):
#: twice the budget above, because each cell may be off by B the other way.
NEIGHBOUR_CELL_LIMIT_S = 3.0e-6

#: Time error at the moment the source is lost. Estimate: the network's
#: share of the budget leaves the end application a few hundred ns (Ericsson
#: names 400 ns of margin), so 0.3 us is taken as the sled's error when
#: locked. Range 0.1 to 1.1 us.
X0_S = 0.3e-6
X0_RANGE_S = (0.1e-6, 1.1e-6)

#: The residual frequency offset while SyncE still arrives. Estimate: the
#: network's frequency is traceable to a primary reference, so the sled's
#: residual is the loop's, about 1e-12. Range 1e-13 to 1e-11.
SYNCE_RESIDUAL = 1e-12
SYNCE_RESIDUAL_RANGE = (1e-13, 1e-11)

ESTIMATE = "estimate"

#: The ratings as the reseller's copy of Dell's guide states them.
RATED_HOLDOVER_HOURS = (4, 8)
RATING_SOURCE = (
    "ServNet UK, a reseller's copy of Dell's XR8720t technical guide: "
    "'an optional Microchip PLL module for PTP/SyncE with a 4- or 8-hour "
    "OCXO (not at initial launch)'"
)
RATING_URL = "https://www.servnetuk.com/datasheet/dell-poweredge-xr8720t"
BUDGET_SOURCE = (
    "ITU-T G.8271 accuracy level 4, 1.5 us (read in Calnex's one-page "
    "summary, not the Recommendation); 3GPP TS 38.133's 3 us between "
    "neighbouring cells (read in Ericsson Technology Review, not the 3GPP "
    "document)"
)


@dataclass(frozen=True)
class Oscillator:
    """A local oscillator's free-running behaviour. Every number is an
    estimate with the range it was chosen from."""

    name: str
    label: str
    y0: float
    y0_range: tuple[float, float]
    aging_per_day: float
    aging_range: tuple[float, float]
    temp_coeff_per_c: float
    temp_coeff_range: tuple[float, float]
    source: str

    @property
    def aging_per_s(self) -> float:
        return self.aging_per_day / SECONDS_PER_DAY


OCXO = Oscillator(
    name="ocxo",
    label="Oven-controlled crystal (the optional timing module)",
    y0=1e-11,
    y0_range=(1e-12, 1e-10),
    aging_per_day=5e-11,
    aging_range=(1e-11, 5e-10),
    temp_coeff_per_c=1e-12,
    temp_coeff_range=(1e-13, 1e-11),
    source=ESTIMATE,
)

TCXO = Oscillator(
    name="tcxo",
    label="Plain temperature-compensated crystal (no module)",
    y0=1e-9,
    y0_range=(1e-10, 1e-8),
    aging_per_day=1e-9,
    aging_range=(1e-10, 1e-8),
    temp_coeff_per_c=5e-11,
    temp_coeff_range=(1e-11, 5e-10),
    source=ESTIMATE,
)

OSCILLATORS = {OCXO.name: OCXO, TCXO.name: TCXO}


def _rates(osc: Oscillator, delta_t_c: float, synce_kept: bool) -> tuple[float, float]:
    """(y, a per second) for one case."""
    if synce_kept:
        return SYNCE_RESIDUAL, 0.0
    return osc.y0 + osc.temp_coeff_per_c * abs(delta_t_c), osc.aging_per_s


def time_error_s(
    t_s: float,
    x0_s: float,
    osc: Oscillator,
    delta_t_c: float = 0.0,
    synce_kept: bool = False,
) -> float:
    """Time error t_s seconds after the source was lost."""
    y, a = _rates(osc, delta_t_c, synce_kept)
    return x0_s + y * t_s + 0.5 * a * t_s * t_s


def holdover_s(
    budget_s: float,
    x0_s: float,
    osc: Oscillator,
    delta_t_c: float = 0.0,
    synce_kept: bool = False,
) -> float:
    """Seconds until the time error reaches the budget (closed form)."""
    margin = budget_s - x0_s
    if margin <= 0:
        return 0.0
    y, a = _rates(osc, delta_t_c, synce_kept)
    if a == 0:
        return margin / y
    return (-y + sqrt(y * y + 2 * a * margin)) / a


def max_offset_for_rating(rating_s: float, margin_s: float, osc: Oscillator) -> float:
    """Reading a rating backwards: the largest residual offset (temperature
    included) that keeps the error inside ``margin_s`` for ``rating_s`` with
    this oscillator's aging. An inference from the model, not a vendor
    figure."""
    return (margin_s - 0.5 * osc.aging_per_s * rating_s * rating_s) / rating_s


@dataclass(frozen=True)
class HoldoverCase:
    id: str
    label: str
    oscillator: Oscillator
    delta_t_c: float
    synce_kept: bool


#: The five cases of DCI-144's table, in its order.
CASES: tuple[HoldoverCase, ...] = (
    HoldoverCase("ocxo-both-lost", "OCXO, PTP and SyncE both lost", OCXO, 0.0, False),
    HoldoverCase("ocxo-warming", "OCXO, cabinet warming 5 °C", OCXO, 5.0, False),
    HoldoverCase("ocxo-synce-kept", "OCXO, PTP lost, SyncE kept", OCXO, 0.0, True),
    HoldoverCase("tcxo-both-lost", "Plain crystal (TCXO), both lost", TCXO, 0.0, False),
    HoldoverCase("tcxo-swing", "TCXO, 20 °C swing", TCXO, 20.0, False),
)


def case_row(case: HoldoverCase, budget_s: float = TDD_BUDGET_S, x0_s: float = X0_S) -> dict:
    y, a = _rates(case.oscillator, case.delta_t_c, case.synce_kept)
    t = holdover_s(budget_s, x0_s, case.oscillator, case.delta_t_c, case.synce_kept)
    return {
        "id": case.id,
        "label": case.label,
        "oscillator": case.oscillator.name,
        "x0_ns": x0_s * 1e9,
        "y0": SYNCE_RESIDUAL if case.synce_kept else case.oscillator.y0,
        "aging_per_day": 0.0 if case.synce_kept else case.oscillator.aging_per_day,
        "y_temp": 0.0 if case.synce_kept else case.oscillator.temp_coeff_per_c * case.delta_t_c,
        "residual_offset": y,
        "holdover_s": t,
        "holdover_hours": t / SECONDS_PER_HOUR,
    }


def table(budget_s: float = TDD_BUDGET_S, x0_s: float = X0_S) -> list[dict]:
    return [case_row(c, budget_s, x0_s) for c in CASES]


def rating_reads(budget_s: float = TDD_BUDGET_S, x0_s: float = X0_S) -> list[dict]:
    """The 4 h and 8 h ratings read backwards on the OCXO preset's aging."""
    margin = budget_s - x0_s
    return [
        {
            "rating_hours": h,
            "max_residual_offset": max_offset_for_rating(h * SECONDS_PER_HOUR, margin, OCXO),
        }
        for h in RATED_HOLDOVER_HOURS
    ]
