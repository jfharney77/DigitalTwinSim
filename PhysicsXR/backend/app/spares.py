"""A spares kit for the edge site (DCI-074).

What to leave in the cabinet before anything fails. Failures between two
site visits are Poisson; a kit of ``S`` spares runs out only when more than
``S`` parts fail; and the twin's own engine decides how fast parts wear and
what running one short costs. Nothing here changes a trace: the planner
runs the pure engine on the scenario's opening conditions and reads the
answers.

Three things in this module are *not* measurements, and the response says so
wherever they appear:

* The failure rates. Only the two drive rates are published field figures
  that were opened (Backblaze). The supply's is derived from one telecom
  supply's published MTBF prediction (Advanced Energy DS1100SDC-3), which
  is not a field rate; no figure for a server fan could be read, so that
  one is an estimate.
* The wear rules. Bearing fatigue life is a count of revolutions, so hours
  of life go as 1/speed; but a fan maker (ebm-papst) says grease life, not
  fatigue, usually ends a fan, and that it is "not standardized". The
  linear rpm term is therefore a direction, not a calibrated law. The
  halving of life per 15 K is SKF's figure for one grease over 55 to 100 °C
  bearing temperature, applied here to intake-air temperature and, by
  analogy, to supplies and drives.
* Every price. They are illustrative.

Pure: no I/O, no clock, no randomness (AST-checked in
``tests/test_spares.py``).
"""

from __future__ import annotations

import math
from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel

from .constants import value as C
from .engine import effective_psu_w, fan_wall, on_a_full_battery, simulate
from .models import Constant, Scenario, SimEvent, SimState

Part = Literal["fan", "psu", "drive"]
Policy = Literal["roll", "wait"]

DAYS_PER_YEAR = 365.0
DAYS_PER_MONTH = DAYS_PER_YEAR / 12.0
#: The kit sizes compared, 0 to MAX_SPARES of each part.
MAX_SPARES = 5
#: Filter ages sampled across the visit interval (start, three between, end).
AGE_SAMPLES = 5
#: Ticks at the end of a settled run that are averaged.
SETTLE_WINDOW = 120
#: The filter-age slider's own upper bound (``Environment.filter_months``).
MAX_FILTER_MONTHS = 24.0

_BACKBLAZE_HDD = (
    "Backblaze Drive Stats for 2024 (opened 2026-12-09): 'The 2024 AFR for "
    "all drives listed was 1.57%', over 298,954 data-centre drives"
)
_BACKBLAZE_SSD = (
    "Backblaze SSD Edition: 2023 Mid-Year Drive Stats Review (opened "
    "2026-12-09): 'the lifetime AFR for all of our SSDs was 0.90%', over "
    "3,144 storage-server boot drives"
)
_ARTESYN = (
    "Advanced Energy (Artesyn) DS1100SDC-3 series datasheet, Rev. 03.18.22 "
    "(opened 2026-12-10): a 1U, 1100 W, −36 to −72 V DC rack supply; 'MTBF "
    "Telcordia SR232 at 40degC, nominal input, full load', minimum 200 kHr"
)
_SKF = (
    "SKF Evolution, 'Improved grease-life model for Y-bearings' (2003, "
    "opened 2026-12-09): 'the life is reduced by around a factor of two "
    "when the temperature is increased by 15 °C', stated for one grease "
    "over 55 to 100 °C bearing temperature"
)

SPARES_CONSTANTS: dict[str, Constant] = {
    # --- Failure rates at reference conditions -----------------------------
    "afr_fan_ref": Constant(
        value=1.5, unit="% per year",
        source="estimate — no published field failure rate for a server fan was "
               "found. Fan makers publish an L10 life (90% survive, free air, "
               "rated voltage) instead; on 2026-12-10 Sanyo Denki's own PDFs "
               "returned HTTP 403 and the distributor copies (Mouser, Arrow) did "
               "not answer, so no figure was read",
        estimated=True,
        blurb="Annual failure rate of one fan at the reference speed and air temperature.",
    ),
    "afr_psu_ref": Constant(
        value=2.14, unit="% per year",
        source="estimate derived from a published prediction — " + _ARTESYN + ". "
               "As a constant rate, 1 − exp(−8760/200,000) = 4.29% a year at "
               "40 °C; taken to the 25 °C reference with this model's own "
               "halving per 15 K, 2.14%. A Telcordia prediction is not a "
               "field rate, the figure is a minimum MTBF (so the rate is an "
               "upper bound for that unit), and the unit is not Dell's",
        estimated=True,
        blurb="Annual failure rate of one power supply at the reference air "
              "temperature, from a −48 V DC 1100 W telecom supply's published "
              "MTBF; not a field rate.",
    ),
    "afr_ssd_ref": Constant(
        value=0.90, unit="% per year", source=_BACKBLAZE_SSD, estimated=False,
        blurb="Annual failure rate of one SSD. A data-hall fleet figure; taking "
              "it as the rate at this model's reference drive temperature is "
              "the model's assumption.",
    ),
    "afr_hdd_ref": Constant(
        value=1.57, unit="% per year", source=_BACKBLAZE_HDD, estimated=False,
        blurb="Annual failure rate of one spinning drive. A data-hall fleet "
              "figure; taking it as the rate at this model's reference drive "
              "temperature, with no vibration, is the model's assumption.",
    ),
    # --- Wear rules ---------------------------------------------------------
    "wear_rpm_ref_pct": Constant(
        value=40, unit="% rpm",
        source="estimate — the fan speed the reference failure rate is taken at",
        estimated=True,
        blurb="Fan wear goes as mean rpm over this. Bearing fatigue life is a "
              "count of revolutions, so its hours go as 1/speed; grease life, "
              "which usually ends a fan first, has no standard speed law.",
    ),
    "wear_t_ref_c": Constant(
        value=25, unit="°C",
        source="estimate — the intake-air temperature the fan and supply rates are taken at",
        estimated=True,
        blurb="Reference intake-air temperature for fan and power-supply wear.",
    ),
    "wear_drive_t_ref_c": Constant(
        value=35, unit="°C",
        source="estimate — about where this model's drives settle in 25 °C air",
        estimated=True,
        blurb="Reference drive temperature for drive wear.",
    ),
    "wear_delta_t_half_k": Constant(
        value=15, unit="K",
        source="estimate — " + _SKF + ". Applied here to intake-air "
               "temperature, outside that range, and to supplies and drives by analogy",
        estimated=True,
        blurb="Temperature rise that doubles the failure rate.",
    ),
    "wear_cold_floor": Constant(
        value=0.5, unit="× the reference rate",
        source="estimate — after the same SKF article's 'rule of doubling "
               "grease life only once' below the grease's reference temperature",
        estimated=True,
        blurb="Cold air never credits more than one doubling of life.",
    ),
    "wear_vib_hdd_roadside": Constant(
        value=1.5, unit="× the reference rate",
        source="estimate — roadside-cabinet vibration class", estimated=True,
        blurb="Extra spinning-drive wear under roadside vibration. SSDs take none.",
    ),
    "wear_vib_hdd_vehicle": Constant(
        value=3.0, unit="× the reference rate",
        source="estimate — in-vehicle vibration class", estimated=True,
        blurb="Extra spinning-drive wear in a vehicle. SSDs take none.",
    ),
    # --- Money (all illustrative) -------------------------------------------
    "price_fan": Constant(
        value=60, unit="USD", source="estimate — illustrative part price", estimated=True,
        blurb="One spare fan."),
    "price_psu": Constant(
        value=450, unit="USD", source="estimate — illustrative part price", estimated=True,
        blurb="One spare power supply."),
    "price_ssd": Constant(
        value=400, unit="USD", source="estimate — illustrative part price", estimated=True,
        blurb="One spare SSD."),
    "price_hdd": Constant(
        value=250, unit="USD", source="estimate — illustrative part price", estimated=True,
        blurb="One spare spinning drive."),
    "carrying_rate": Constant(
        value=0.25, unit="fraction of price per year",
        source="estimate — illustrative inventory carrying rate", estimated=True,
        blurb="What a spare costs to hold: capital, shelf, loss. Holding cost "
              "per visit interval is price × this × days ÷ 365."),
    "roll_cost": Constant(
        value=600, unit="USD", source="estimate — illustrative", estimated=True,
        blurb="One unplanned trip to the site."),
    "server_day_value": Constant(
        value=400, unit="USD per day", source="estimate — illustrative", estimated=True,
        blurb="What one server's full service is worth for a day; a throttled "
              "or dark server loses its share of this."),
    "energy_price": Constant(
        value=0.15, unit="USD per kWh", source="estimate — illustrative", estimated=True,
        blurb="Price of the extra wall energy a degraded server draws."),
    "drive_degraded_fraction": Constant(
        value=0.25, unit="fraction of a server-day",
        source="estimate — illustrative; the engine has no failed-drive state",
        estimated=True,
        blurb="Service lost per day with one drive missing. Not from the trace."),
}


def K(name: str) -> float:
    return SPARES_CONSTANTS[name].value


# --- Models -----------------------------------------------------------------

class SparesSite(CamelModel):
    """What the operator decides or knows about the site."""

    servers: int = Field(6, ge=1, le=48)
    visit_days: int = Field(90, ge=7, le=365)
    roll_cost: float = Field(K("roll_cost"), ge=0, le=10000)
    # roll = an unplanned trip on every stock-out; wait = run short until
    # the next visit.
    policy: Policy = "roll"


class SparesCosts(CamelModel):
    """Holding cost per spare per visit interval; None derives it from the
    illustrative part price and carrying rate. The rest price a degraded day."""

    hold_fan: float | None = Field(None, ge=0)
    hold_psu: float | None = Field(None, ge=0)
    hold_drive: float | None = Field(None, ge=0)
    server_day_value: float = Field(K("server_day_value"), ge=0)
    energy_price: float = Field(K("energy_price"), ge=0)


class SparesRequest(CamelModel):
    scenario: Scenario
    site: SparesSite = SparesSite()
    costs: SparesCosts = SparesCosts()


class Conditions(CamelModel):
    """The state summary wear is computed from."""

    rpm_mean_pct: float
    inlet_c: float
    drive_temp_c: float
    drive_type: str = "ssd"
    vibration: str = "none"


class Wear(CamelModel):
    multiplier: float
    rpm_factor: float = 1.0
    temp_factor: float = 1.0
    vib_factor: float = 1.0


class KitRow(CamelModel):
    spares: int
    stockout_pct: float        # P(more than this many fail before the visit)
    expected_short: float      # parts short at the visit, on average
    degraded_part_days: float  # part-days spent one short, if nobody rolls
    cost: float                # USD per visit interval, under the policy


class Degraded(CamelModel):
    """What one part short means, from the engine's own run."""

    modelled: bool             # False: the engine has no such state
    shutdown: bool = False
    shutdown_reason: str = ""
    extra_wall_w: float = 0.0
    work_lost_pct: float = 0.0
    cpu_temp_rise_c: float = 0.0
    fan_rpm_pct: float | None = None
    sag_floor_pct: float | None = None         # lowest feed the server rides, one short
    sag_floor_healthy_pct: float | None = None  # the same with every part alive
    day_cost: float            # USD per part-day short
    text: str


class PartPlan(CamelModel):
    part: Part
    label: str
    per_server: int
    installed: int
    afr_ref_pct: float
    afr_ref_estimated: bool
    afr_ref_source: str
    wear: Wear
    afr_pct: float
    mu: float                  # failures expected between two visits
    recommended: int
    at_limit: bool             # the search stopped at MAX_SPARES
    stockout_pct: float
    stockout_pct_one_fewer: float | None
    expected_short: float
    degraded_part_days: float
    hold_cost: float           # per spare per visit interval
    expected_cost: float
    table: list[KitRow]
    reason: str
    degraded: Degraded
    # Fans only: the same site with a filter that stays clean.
    clean_filter_mu: float | None = None
    clean_filter_stockout_pct: float | None = None


class SiteConditions(CamelModel):
    conditions: Conditions
    dust: str
    filter_months_start: float
    filter_months_end: float
    fouling_start_pct: float
    fouling_end_pct: float
    rpm_start_pct: float
    rpm_end_pct: float
    fans_at_cap: bool
    # False when the build shuts down in these conditions with every part alive.
    survives: bool
    note: str = ""


class SparesPlan(CamelModel):
    site: SparesSite
    conditions: SiteConditions
    parts: list[PartPlan]
    kit_cost: float
    caveats: list[str]
    constants: dict[str, Constant]


# --- Poisson arithmetic -------------------------------------------------------

def poisson_pmf(mu: float, k: int) -> float:
    if mu <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-mu + k * math.log(mu) - math.lgamma(k + 1))


def poisson_tail(mu: float, s: int) -> float:
    """P(D > s) for D ~ Poisson(mu): the chance a kit of s runs out."""
    if mu <= 0:
        return 0.0
    below = sum(poisson_pmf(mu, k) for k in range(s + 1))
    if below < 0.5:
        return 1.0 - below
    # Sum the tail itself where 1 - below would lose digits.
    total, k = 0.0, s + 1
    while True:
        term = poisson_pmf(mu, k)
        total += term
        if k > mu and term < 1e-18:
            return total
        k += 1


def expected_short(mu: float, s: int) -> float:
    """E[(D - s)+]: parts short at the visit. Equals the sum of P(D > j)
    for j >= s."""
    if mu <= 0:
        return 0.0
    total, j = 0.0, s
    while True:
        term = poisson_tail(mu, j)
        total += term
        if j > mu and term < 1e-18:
            return total
        j += 1


def degraded_part_days(mu: float, s: int, visit_days: float) -> float:
    """Part-days spent short before the visit when nobody rolls.

    The j-th failure of a Poisson stream lands at an Erlang time; it leaves
    (T - t_j)+ days to wait, whose mean is T·[P(D >= j) - (j/mu)·P(D >= j+1)].
    Summed over the failures the kit cannot cover, j > s."""
    if mu <= 0:
        return 0.0
    total, j = 0.0, s + 1
    while True:
        term = poisson_tail(mu, j - 1) - (j / mu) * poisson_tail(mu, j)
        total += term
        if j > mu and abs(term) < 1e-18:
            return visit_days * total
        j += 1


def demand(servers: int, per_server: int, afr_pct: float, visit_days: float) -> float:
    """mu = n · c · AFR · T, with AFR per year and T in days."""
    return servers * per_server * (afr_pct / 100.0) * visit_days / DAYS_PER_YEAR


def kit_cost(mu: float, s: int, hold: float, site: SparesSite, day_cost: float) -> float:
    """Cost per visit interval of keeping s spares of one part."""
    if site.policy == "roll":
        return hold * s + poisson_tail(mu, s) * site.roll_cost
    return hold * s + degraded_part_days(mu, s, site.visit_days) * day_cost


def best_kit(mu: float, hold: float, site: SparesSite, day_cost: float) -> tuple[int, list[KitRow]]:
    """The cheapest kit size by direct enumeration over 0..MAX_SPARES; a tie
    goes to the smaller kit. Enumeration is needed, not only kept for
    clarity: under the roll policy the cost is convex in s only while
    mu <= 2 (see ``tests/test_spares.py``)."""
    rows = [
        KitRow(
            spares=s,
            stockout_pct=round(100 * poisson_tail(mu, s), 4),
            expected_short=round(expected_short(mu, s), 6),
            degraded_part_days=round(degraded_part_days(mu, s, site.visit_days), 4),
            cost=round(kit_cost(mu, s, hold, site, day_cost), 2),
        )
        for s in range(MAX_SPARES + 1)
    ]
    exact = [kit_cost(mu, s, hold, site, day_cost) for s in range(MAX_SPARES + 1)]
    best = min(range(MAX_SPARES + 1), key=lambda s: (exact[s], s))
    return best, rows


# --- Wear ---------------------------------------------------------------------

def _temp_factor(temp_c: float, ref_c: float) -> float:
    return max(K("wear_cold_floor"), 2.0 ** ((temp_c - ref_c) / K("wear_delta_t_half_k")))


def wear_multiplier(state_summary: Conditions, part: Part) -> Wear:
    """How many times the reference failure rate this part sees."""
    s = state_summary
    if part == "fan":
        rpm = s.rpm_mean_pct / K("wear_rpm_ref_pct")
        temp = _temp_factor(s.inlet_c, K("wear_t_ref_c"))
        return Wear(multiplier=rpm * temp, rpm_factor=rpm, temp_factor=temp)
    if part == "psu":
        temp = _temp_factor(s.inlet_c, K("wear_t_ref_c"))
        return Wear(multiplier=temp, temp_factor=temp)
    temp = _temp_factor(s.drive_temp_c, K("wear_drive_t_ref_c"))
    vib = 1.0
    if s.drive_type == "hdd":
        vib = {"roadside": K("wear_vib_hdd_roadside"),
               "vehicle": K("wear_vib_hdd_vehicle")}.get(s.vibration, 1.0)
    return Wear(multiplier=temp * vib, temp_factor=temp, vib_factor=vib)


# --- Reading the engine ---------------------------------------------------------

class Settled(CamelModel):
    """A settled run of the opening conditions, averaged over its last ticks."""

    powered_on: bool
    shutdown_reason: str
    rpm_pct: float
    fan_power_w: float
    ac_power_w: float
    drive_temp_c: float
    inlet_c: float
    fouling_pct: float
    work_lost_pct: float
    cpu_temp_c: float
    alive_psus: int
    fan_ceiling: bool


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def settled(scenario: Scenario, filter_months: float | None = None,
            events: list[SimEvent] | None = None) -> Settled:
    """Run the scenario's opening conditions (its own events dropped) from
    cold for the engine's warm-start settling time and average the end."""
    env = scenario.environment
    if filter_months is not None:
        env = env.model_copy(update={"filter_months": filter_months})
    trace, _, summary = simulate(scenario.model_copy(update={
        # Wear, not battery runtime: a DC build settles on a full supply.
        "config": on_a_full_battery(scenario.config),
        "environment": env, "events": list(events or []), "warm_start": False,
        "duration_s": int(C("warm_start_settle_seconds")),
    }))
    last = trace[-1]
    live: list[SimState] = [st for st in trace[-SETTLE_WINDOW:] if st.powered_on]
    if not last.powered_on or not live:
        live = [st for st in trace if st.powered_on][-SETTLE_WINDOW:]
    return Settled(
        powered_on=last.powered_on,
        shutdown_reason=summary.shutdown_reason,
        rpm_pct=_mean([st.fan_rpm_pct for st in live]),
        fan_power_w=_mean([st.fan_power_w for st in live]),
        ac_power_w=_mean([st.ac_power_w for st in live]),
        drive_temp_c=_mean([st.drive_temp_c for st in live]) if live else last.drive_temp_c,
        inlet_c=last.inlet_effective_c,
        fouling_pct=last.fouling_pct,
        work_lost_pct=_mean([
            max(st.perf_lost_pct, st.accel_perf_lost_pct, st.gpu_perf_lost_pct) for st in live
        ]),
        cpu_temp_c=_mean([st.cpu_temp_c for st in live]) if live else last.cpu_temp_c,
        alive_psus=last.alive_psus,
        fan_ceiling=bool(live) and all(st.fan_ceiling for st in live),
    )


def filter_ages(scenario: Scenario, visit_days: float) -> list[float]:
    """Filter ages sampled across the interval: the scenario's own age at the
    start, plus the months the interval adds, the filter left alone."""
    start = scenario.environment.filter_months
    span = visit_days / DAYS_PER_MONTH
    return [
        min(MAX_FILTER_MONTHS, start + span * i / (AGE_SAMPLES - 1))
        for i in range(AGE_SAMPLES)
    ]


def _trapezoid(values: list[float]) -> float:
    """Mean over evenly spaced samples, end points at half weight."""
    return (sum(values) - 0.5 * (values[0] + values[-1])) / (len(values) - 1)


def sag_floor_pct(ac_w: float, alive_psus: int, psu_w: float) -> float:
    """Lowest feed voltage (% of nominal) the engine rides through: input
    current ac/V must stay inside alive × rating ÷ nominal × margin, and
    nothing rides below the deep cut-off."""
    limit_w = alive_psus * psu_w * C("psu_input_margin")
    if limit_w <= 0:
        return 100.0
    return max(C("brownout_deep_cutoff_pct"), 100.0 * ac_w / limit_w)


def _day_cost(extra_wall_w: float, work_lost_pct: float, costs: SparesCosts) -> float:
    """USD per day one part short: the extra wall energy (never a credit;
    fewer watts at the fan cap is lost airflow, not a saving) plus the work
    the throttle takes."""
    return (
        max(0.0, extra_wall_w) * 24.0 / 1000.0 * costs.energy_price
        + work_lost_pct / 100.0 * costs.server_day_value
    )


def fan_degraded(base: Settled, short: Settled, costs: SparesCosts) -> Degraded:
    if not short.powered_on:
        return Degraded(
            modelled=True, shutdown=True, shutdown_reason=short.shutdown_reason,
            work_lost_pct=100.0, day_cost=round(costs.server_day_value, 2),
            text=f"With one fan dead the server shuts down ({short.shutdown_reason}).",
        )
    extra = short.ac_power_w - base.ac_power_w
    # Work the missing part costs, over what the healthy server already loses.
    lost = max(0.0, short.work_lost_pct - base.work_lost_pct)
    rise = short.cpu_temp_c - base.cpu_temp_c
    cost = _day_cost(extra, lost, costs)
    further = "a further " if base.work_lost_pct >= 0.5 else ""
    work = (
        f"throttles away {further}{lost:.0f}% of its work" if lost >= 0.5
        else f"loses no {'more ' if further else ''}work"
    )
    heat = (
        f"runs {abs(rise):.1f} °C {'hotter' if rise > 0 else 'cooler'}"
        if abs(rise) >= 0.05 else "is no hotter"
    )
    if base.fan_ceiling:
        # Already flat out: nothing left to buy, so the loss is air, not watts.
        text = (
            f"The fans are already at {base.rpm_pct:.0f}% rpm, so with one dead "
            f"the others cannot speed up: the server draws {-extra:.1f} W less at "
            f"the wall, its processor runs {rise:.1f} °C hotter, and it {work}."
        )
    else:
        text = (
            f"With one fan dead the others run at {short.rpm_pct:.0f}% rpm "
            f"(from {base.rpm_pct:.0f}%), the server draws {extra:+.1f} W at the "
            f"wall, its processor {heat}, and it {work}."
        )
    return Degraded(
        modelled=True, extra_wall_w=round(extra, 1), work_lost_pct=round(lost, 1),
        cpu_temp_rise_c=round(rise, 1), fan_rpm_pct=round(short.rpm_pct, 1),
        day_cost=round(cost, 2), text=text,
    )


def psu_degraded(scenario: Scenario, base: Settled, short: Settled,
                 costs: SparesCosts) -> Degraded:
    if not short.powered_on:
        return Degraded(
            modelled=True, shutdown=True, shutdown_reason=short.shutdown_reason,
            work_lost_pct=100.0, day_cost=round(costs.server_day_value, 2),
            text=f"With one supply out the server is dark ({short.shutdown_reason}).",
        )
    if scenario.config.feed == "dc48":
        # The sag floor is AC arithmetic; a battery has no feed to sag.
        extra = short.ac_power_w - base.ac_power_w
        lost = max(0.0, short.work_lost_pct - base.work_lost_pct)
        return Degraded(
            modelled=True, extra_wall_w=round(extra, 1),
            work_lost_pct=round(lost, 1),
            day_cost=round(_day_cost(extra, lost, costs), 2),
            text=(
                f"With one supply out the other carries the load ({extra:+.1f} W "
                "at its input), from the same battery and cable."
            ),
        )
    psu_w = effective_psu_w(scenario.config)
    healthy = sag_floor_pct(base.ac_power_w, base.alive_psus, psu_w)
    one = sag_floor_pct(short.ac_power_w, short.alive_psus, psu_w)
    extra = short.ac_power_w - base.ac_power_w
    # Work the missing part costs, over what the healthy server already loses.
    lost = max(0.0, short.work_lost_pct - base.work_lost_pct)
    cost = _day_cost(extra, lost, costs)
    margin = (
        f"The feed can now sag only to {one:.0f}% of nominal before the input "
        f"trips, against {healthy:.0f}% with both. That lost margin is not priced."
        if one > healthy + 0.05 else
        f"The feed can still sag to {one:.0f}% of nominal, the same as with both."
    )
    return Degraded(
        modelled=True, extra_wall_w=round(extra, 1), work_lost_pct=round(lost, 1),
        sag_floor_pct=round(one, 1), sag_floor_healthy_pct=round(healthy, 1),
        day_cost=round(cost, 2),
        text=(
            f"With one supply out the other carries the load ({extra:+.1f} W at "
            f"the wall). {margin}"
        ),
    )


def drive_degraded(costs: SparesCosts) -> Degraded:
    cost = K("drive_degraded_fraction") * costs.server_day_value
    return Degraded(
        modelled=False, day_cost=round(cost, 2),
        text=(
            "The engine has no failed-drive state, so a day one drive short "
            f"is priced at an illustrative {100 * K('drive_degraded_fraction'):.0f}% "
            "of a server-day, not from a trace."
        ),
    )


def _hold(price: float, override: float | None, visit_days: float) -> float:
    if override is not None:
        return override
    return price * K("carrying_rate") * visit_days / DAYS_PER_YEAR


def _part_plan(part: Part, label: str, per_server: int, afr_name: str, wear: Wear,
               hold: float, site: SparesSite, degraded: Degraded, reason: str) -> PartPlan:
    ref = SPARES_CONSTANTS[afr_name]
    afr = ref.value * wear.multiplier
    mu = demand(site.servers, per_server, afr, site.visit_days)
    best, rows = best_kit(mu, hold, site, degraded.day_cost)
    return PartPlan(
        part=part, label=label, per_server=per_server,
        installed=site.servers * per_server,
        afr_ref_pct=ref.value, afr_ref_estimated=ref.estimated, afr_ref_source=ref.source,
        wear=Wear(
            multiplier=round(wear.multiplier, 4), rpm_factor=round(wear.rpm_factor, 4),
            temp_factor=round(wear.temp_factor, 4), vib_factor=round(wear.vib_factor, 4),
        ),
        afr_pct=round(afr, 4), mu=round(mu, 5),
        recommended=best, at_limit=best == MAX_SPARES,
        stockout_pct=rows[best].stockout_pct,
        stockout_pct_one_fewer=rows[best - 1].stockout_pct if best > 0 else None,
        expected_short=rows[best].expected_short,
        degraded_part_days=rows[best].degraded_part_days,
        hold_cost=round(hold, 2), expected_cost=rows[best].cost,
        table=rows, reason=reason, degraded=degraded,
    )


CAVEATS = [
    "The fan and power-supply failure rates are estimates: no published "
    "field rate was found. The supply's is derived from one telecom "
    "supply's MTBF prediction, which is not a field rate. The drive "
    "rates are Backblaze's data-hall fleet figures. Every price is "
    "illustrative.",
    "The wear rules are directions, not calibrated laws: rpm enters "
    "linearly, and the rate doubles per 15 K, a published grease-life figure "
    "applied outside the range it was stated for.",
    "Failures are treated as independent. One dusty site wears all its fans "
    "together, so the real chance of running out is higher than the figure "
    "shown, and more so the dustier the site.",
    "A spare in the cabinet is assumed to be fitted at no cost; on the "
    "XR8000 sleds the fans are cabled, not hot-swap.",
]


def plan(scenario: Scenario, site: SparesSite | None = None,
         costs: SparesCosts | None = None) -> SparesPlan:
    """The spares kit for this build at this site."""
    site = site or SparesSite()
    costs = costs or SparesCosts()
    cfg, env = scenario.config, scenario.environment
    n_fans = fan_wall(cfg)[0]

    ages = filter_ages(scenario, site.visit_days)
    runs = [settled(scenario, age) for age in ages]
    mid_age = ages[AGE_SAMPLES // 2]
    base = runs[AGE_SAMPLES // 2]
    survives = all(r.powered_on for r in runs)
    cond = Conditions(
        rpm_mean_pct=round(_trapezoid([r.rpm_pct for r in runs]), 2),
        inlet_c=env.inlet_c,
        drive_temp_c=round(_trapezoid([r.drive_temp_c for r in runs]), 2),
        drive_type=cfg.drive_type, vibration=env.vibration,
    )

    fan_short = settled(scenario, mid_age, [SimEvent(at_s=0, action="kill-fan", index=0)])
    psu_short = settled(scenario, mid_age, [SimEvent(at_s=0, action="kill-psu")])

    t_ref, d_ref = K("wear_t_ref_c"), K("wear_drive_t_ref_c")
    w_fan = wear_multiplier(cond, "fan")
    w_psu = wear_multiplier(cond, "psu")
    w_drive = wear_multiplier(cond, "drive")
    floor_note = " (the cold-air floor)" if w_psu.temp_factor == K("wear_cold_floor") else ""

    fan = _part_plan(
        "fan", "Fan", n_fans, "afr_fan_ref", w_fan,
        _hold(K("price_fan"), costs.hold_fan, site.visit_days), site,
        fan_degraded(base, fan_short, costs),
        f"Fans average {cond.rpm_mean_pct:.0f}% rpm between visits against a "
        f"{K('wear_rpm_ref_pct'):.0f}% reference (×{w_fan.rpm_factor:.2f}), and the "
        f"intake air's temperature is {cond.inlet_c:g} °C against {t_ref:g} °C "
        f"(×{w_fan.temp_factor:.2f}{floor_note}): wear ×{w_fan.multiplier:.2f}.",
    )
    psu = _part_plan(
        "psu", "Power supply", cfg.psu_count, "afr_psu_ref", w_psu,
        _hold(K("price_psu"), costs.hold_psu, site.visit_days), site,
        psu_degraded(scenario, base, psu_short, costs),
        f"Supplies breathe intake air whose temperature is {cond.inlet_c:g} °C "
        f"against {t_ref:g} °C: wear ×{w_psu.multiplier:.2f}{floor_note}. "
        "Fan rpm does not enter.",
    )
    hdd = cfg.drive_type == "hdd"
    drive = _part_plan(
        "drive", "Spinning drive" if hdd else "SSD", cfg.drives,
        "afr_hdd_ref" if hdd else "afr_ssd_ref", w_drive,
        _hold(K("price_hdd") if hdd else K("price_ssd"), costs.hold_drive, site.visit_days),
        site, drive_degraded(costs),
        f"Drives settle at a temperature of {cond.drive_temp_c:.0f} °C against "
        f"{d_ref:g} °C (×{w_drive.temp_factor:.2f}); vibration "
        f"×{w_drive.vib_factor:.2f}"
        + (" on spinning drives" if hdd else ", which SSDs do not feel")
        + f": wear ×{w_drive.multiplier:.2f}.",
    )

    # The second lever: the same site with a filter that stays clean.
    clean = runs[0] if ages[0] == 0 else settled(scenario, 0.0)
    clean_cond = cond.model_copy(update={"rpm_mean_pct": clean.rpm_pct})
    clean_mu = demand(site.servers, n_fans,
                      K("afr_fan_ref") * wear_multiplier(clean_cond, "fan").multiplier,
                      site.visit_days)
    fan = fan.model_copy(update={
        "clean_filter_mu": round(clean_mu, 5),
        "clean_filter_stockout_pct": round(100 * poisson_tail(clean_mu, fan.recommended), 4),
    })

    note = ""
    if not survives:
        dead = next(r for r in runs if not r.powered_on)
        note = (
            "This build shuts down in these conditions with every part alive "
            f"({dead.shutdown_reason}). Spares are not what it is short of; the "
            "figures below use its last running state."
        )
    parts = [fan, psu, drive]
    return SparesPlan(
        site=site,
        conditions=SiteConditions(
            conditions=cond, dust=env.dust,
            filter_months_start=round(ages[0], 2), filter_months_end=round(ages[-1], 2),
            fouling_start_pct=runs[0].fouling_pct, fouling_end_pct=runs[-1].fouling_pct,
            rpm_start_pct=round(runs[0].rpm_pct, 1), rpm_end_pct=round(runs[-1].rpm_pct, 1),
            fans_at_cap=runs[-1].fan_ceiling, survives=survives, note=note,
        ),
        parts=parts,
        kit_cost=round(sum(p.expected_cost for p in parts), 2),
        caveats=CAVEATS,
        constants=SPARES_CONSTANTS,
    )
