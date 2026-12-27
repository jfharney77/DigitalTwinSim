"""Will the Aurora's 500 W supply trip on the card's millisecond spikes.

The budget trace adds up steady watts and closes at 422 W of 500. This
module asks the question that sum cannot answer (DCI-333, which was written
around this build): a graphics card draws spikes above its rated power for
fractions of a millisecond to a few milliseconds, and a supply's over-power
protection trips on a filtered value. The arithmetic is ``twinkit.psu``;
this file holds the Aurora's figures and the read-out.

It is opt-in and separate: ``GET /api/supply``. The trace does not read it.

Published, read on 2026-12-19:

- Dell: the 500 W 80 PLUS Platinum supply. Nothing else about it.
- NVIDIA: 180 W total graphics power and 600 W required system power for
  the RTX 5060 Ti.
- Intel's ATX12VO design guide 2.0, Table 3-3: the excursions a supply must
  ride out, in two columns. Supplies over 450 W with the 16-pin (12VHPWR)
  connector: 120 % for 100 ms, 160 % for 10 ms, 180 % for 1 ms, 200 % for
  100 microseconds. Supplies of 450 W or less, or without that connector:
  110 / 135 / 145 / 150 %. The same guide reproduces PCI-SIG's ceiling on
  what a card may draw, and asks for 17 ms of hold-up at full load.
- The 80 PLUS Platinum efficiency points.

Not published: the supply's form factor, whether it has the 16-pin
connector, its trip point, its filter, its bulk capacitor, and any
measurement of this card's spikes. So both of Intel's columns are shown, no
trip point is picked, and every spike figure is an estimate.

Two answers are served side by side because they differ by everything:

- ``trips_per_hour``: the catalog item's log-normal spike estimates as
  drawn, with no ceiling. These reproduce its table (0.15 an hour at 125 %
  and 5 ms at both limits).
- ``within_limit_trips_per_hour``: the same spikes clipped at the most
  PCI-SIG lets a card draw for their length. For a 180 W card on this supply
  that is zero at every trip point either Intel column allows.
"""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import NamedTuple, Sequence

from twinkit import psu
from twinkit.models import CamelModel

from .engine import (
    CPU_GAMING_W,
    CPU_MAX_TURBO_W,
    GPU_REQUIRED_SYSTEM_W,
    GPU_TGP_W,
    PSU_GRADE,
    PSU_RATED_W,
    REST_W,
    budget,
)
from .leveling import L

NVIDIA_RTX_5060 = "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/"
INTEL_EXCURSION = "https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/psu-power-excursion/"
INTEL_CARD_LIMITS = "https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/pcie-add-in-card-power-excursions/"
INTEL_HOLD_UP = "https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/voltage-hold-up-time-required/"
EIGHTY_PLUS = "https://www.clearesult.com/80plus/80plus-psu-ratings-explained"

# Intel's Table 3-3, the column for supplies of 450 W or less or without the
# 16-pin connector (read 2026-12-19). ``psu.EXCURSION_TABLE`` is the other
# column. Same durations and duty cycles.
LOWER_EXCURSION_TABLE: tuple[psu.ExcursionRow, ...] = (
    psu.ExcursionRow(110.0, 0.100, 0.50),
    psu.ExcursionRow(135.0, 0.010, 0.25),
    psu.ExcursionRow(145.0, 0.001, 0.20),
    psu.ExcursionRow(150.0, 0.0001, 0.10),
)

# Spike statistics: the catalog item's working and pessimistic sets. Both
# are estimates; no capture of this card was read.
WORKING = psu.SpikeStats(
    rate_hz=20.0, a_median=1.4, a_sigma=0.15, tau_median_s=0.0005, tau_sigma=1.0,
    source="estimate",
)
PESSIMISTIC = psu.SpikeStats(
    rate_hz=20.0, a_median=1.8, a_sigma=0.25, tau_median_s=0.0005, tau_sigma=1.0,
    source="estimate",
)

# Bulk capacitor voltages and the DC-DC stage (estimates, typical of an
# active-PFC supply), and the capacitor the catalog item assumed.
V_BULK, V_MIN, DC_EFF = 390.0, 300.0, 0.95
CATALOG_BULK_UF = 390.0

FILTER_MS: tuple[float, ...] = (1.0, 2.0, 5.0, 10.0, 20.0)
OPP_RATIOS: tuple[float, ...] = (1.1, 1.2, 1.25, 1.3, 1.4, 1.5, 1.6, 1.8)
TARGET_PER_H = 1e-4            # one trip in 10,000 hours
ENVELOPE_FILTER_MS = 5.0
SAMPLE_SEED, SAMPLE_COUNT = 332, 200


class Option(NamedTuple):
    id: str
    name: str
    rated_w: float
    tier: str
    dell_option: bool
    note: str


OPTIONS: tuple[Option, ...] = (
    Option(
        "platinum-500", "500 W 80 PLUS Platinum", float(PSU_RATED_W), PSU_GRADE, True,
        "The supply Dell lists with the RTX 5060 Ti build.",
    ),
    Option(
        "reference-600", "600 W (NVIDIA's required system power)",
        float(GPU_REQUIRED_SYSTEM_W), PSU_GRADE, False,
        "Not a Dell option. The size NVIDIA's page asks for, given the "
        "Platinum efficiency points so the two can be compared.",
    ),
)


class Load(NamedTuple):
    id: str
    name: str
    dc_w: float
    note: str


_GAME = budget(CPU_GAMING_W, GPU_TGP_W, REST_W)
_BOTH = budget(CPU_MAX_TURBO_W, GPU_TGP_W, REST_W)

LOADS: tuple[Load, ...] = (
    Load(
        "both-limits", "Processor and card at their limits", float(_BOTH.dc_load_w),
        f"{_BOTH.cpu_rail_w} W for the processor at the supply, {GPU_TGP_W} W for the "
        f"card and {REST_W} W for the rest: the trace's hardest step.",
    ),
    Load(
        "gaming", "A game running", float(_GAME.dc_load_w),
        f"{_GAME.cpu_rail_w} W for the processor at the supply, {GPU_TGP_W} W for the "
        f"card and {REST_W} W for the rest: where the trace spends its long stage.",
    ),
)


def supply_spec(option: Option, opp_ratio: float = 1.5, opp_tau_s: float = 0.005) -> psu.SupplySpec:
    """The option as a ``SupplySpec``. Its bulk capacitor is the smallest
    that meets Intel's 17 ms at the full rating: an estimate sized from a
    requirement, not a part read from a teardown."""
    return psu.SupplySpec(
        rated_w=option.rated_w,
        tier=option.tier,  # type: ignore[arg-type]
        opp_ratio=opp_ratio,
        opp_tau_s=opp_tau_s,
        bulk_uf=psu.bulk_uf_for_hold_up(option.rated_w, psu.HOLD_UP_REQUIRED_MS, V_BULK, V_MIN, DC_EFF),
        v_bulk=V_BULK,
        v_min=V_MIN,
        dc_eff=DC_EFF,
    )


# --- wire models -------------------------------------------------------------

class FrontierPoint(CamelModel):
    """For one filter speed and one column of Intel's table: the lowest trip
    point that passes, and how often spikes would trip a supply set there."""

    filter_ms: float
    min_opp_percent: float
    trips_per_hour: float                 # spike estimates as drawn
    pessimistic_trips_per_hour: float
    within_limit_trips_per_hour: float    # no spike above PCI-SIG's ceiling


class SupplyLoadRow(CamelModel):
    load_id: str
    dc_w: float
    load_percent: float
    wall_w: float
    heat_w: float
    efficiency_percent: float
    hold_up_ms: float
    # The same load on the 390 µF capacitor the catalog item assumed.
    catalog_hold_up_ms: float
    # Lowest passing trip point per filter, for each column of Intel's table.
    frontier: list[FrontierPoint]         # over 450 W with the 16-pin connector
    lower_frontier: list[FrontierPoint]   # 450 W or less, or without it
    # Largest and smallest rate along the lower column's frontier, which is
    # the least forgiving supply the guide allows.
    worst_trips_per_hour: float
    best_trips_per_hour: float
    worst_within_limit_trips_per_hour: float
    # Trip point, as a percent of the rating, that keeps single-spike trips
    # under one in 10,000 hours with the chart's filter. Never under 100.
    opp_percent_for_target: float
    within_limit_opp_percent_for_target: float


class MapCell(CamelModel):
    trips_per_hour: float
    within_limit_trips_per_hour: float
    passes_excursion_test: bool           # the over-450 W column
    passes_lower_test: bool               # the lower column


class MarginMap(CamelModel):
    load_id: str
    opp_percents: list[float]
    filter_ms: list[float]
    rows: list[list[MapCell]]             # one row per filter speed


class EnvelopePoint(CamelModel):
    ms: float
    percent: float                        # of the supply's rating


class SpikeDot(CamelModel):
    ms: float
    percent: float
    trips: bool
    over_card_limit: bool                 # a spike PCI-SIG does not allow


class Envelope(CamelModel):
    load_id: str
    filter_ms: float
    opp_percent: float
    tolerance: list[EnvelopePoint]
    card_limit: list[EnvelopePoint]
    intel_rows: list[EnvelopePoint]       # the lower column's excursions
    spikes: list[SpikeDot]
    sampled_trips: int
    sampled_over_card_limit: int


class SupplyOption(CamelModel):
    id: str
    name: str
    rated_w: float
    tier: str
    dell_option: bool
    note: str
    bulk_uf: float
    loads: list[SupplyLoadRow]
    margin_maps: list[MarginMap]          # one per load
    envelopes: list[Envelope]             # one per load


class SupplyLoad(CamelModel):
    id: str
    name: str
    dc_w: float
    note: str


class SupplyAssumption(CamelModel):
    label: str
    value: str
    basis: str
    url: str = ""


class SupplyResponse(CamelModel):
    title: str
    intro: str
    lesson: str
    card_w: int
    required_system_w: int
    hold_up_required_ms: float
    target_trips_per_hour: float
    loads: list[SupplyLoad]
    options: list[SupplyOption]
    assumptions: list[SupplyAssumption]
    caveat: str


# --- the read-out ------------------------------------------------------------

def frontier(option: Option, load: Load, table: Sequence[psu.ExcursionRow]) -> list[FrontierPoint]:
    out = []
    for ms in FILTER_MS:
        spec = supply_spec(option, opp_tau_s=ms / 1000.0)
        k = psu.min_opp_ratio_for_excursions(spec, table)
        at = replace(spec, opp_ratio=k)
        out.append(FrontierPoint(
            filter_ms=ms,
            min_opp_percent=round(k * 100.0, 1),
            trips_per_hour=psu.trip_rate_per_hour(at, WORKING, load.dc_w, GPU_TGP_W),
            pessimistic_trips_per_hour=psu.trip_rate_per_hour(at, PESSIMISTIC, load.dc_w, GPU_TGP_W),
            within_limit_trips_per_hour=psu.trip_rate_per_hour(
                at, WORKING, load.dc_w, GPU_TGP_W, within_cem=True),
        ))
    return out


def _percent_for_target(spec: psu.SupplySpec, load: Load, within_cem: bool) -> float:
    k = psu.min_opp_ratio(spec, WORKING, load.dc_w, GPU_TGP_W, TARGET_PER_H, within_cem=within_cem)
    return round(max(100.0, k * 100.0), 1)


def load_row(option: Option, load: Load) -> SupplyLoadRow:
    spec = supply_spec(option, opp_tau_s=ENVELOPE_FILTER_MS / 1000.0)
    wall, heat = psu.wall_and_heat(spec, load.dc_w)
    upper = frontier(option, load, psu.EXCURSION_TABLE)
    lower = frontier(option, load, LOWER_EXCURSION_TABLE)
    rates = [p.trips_per_hour for p in lower]
    return SupplyLoadRow(
        load_id=load.id,
        dc_w=load.dc_w,
        load_percent=round(load.dc_w / option.rated_w * 100.0, 1),
        wall_w=round(wall, 1),
        heat_w=round(heat, 1),
        efficiency_percent=round(psu.efficiency_percent(option.tier, load.dc_w / option.rated_w), 2),
        hold_up_ms=round(psu.hold_up_ms(spec, load.dc_w), 1),
        catalog_hold_up_ms=round(psu.hold_up_ms(replace(spec, bulk_uf=CATALOG_BULK_UF), load.dc_w), 1),
        frontier=upper,
        lower_frontier=lower,
        worst_trips_per_hour=max(rates),
        best_trips_per_hour=min(rates),
        worst_within_limit_trips_per_hour=max(p.within_limit_trips_per_hour for p in lower),
        opp_percent_for_target=_percent_for_target(spec, load, False),
        within_limit_opp_percent_for_target=_percent_for_target(spec, load, True),
    )


def margin_map(option: Option, load: Load) -> MarginMap:
    spec = supply_spec(option)
    taus = [ms / 1000.0 for ms in FILTER_MS]
    free = psu.margin_map(spec, WORKING, load.dc_w, GPU_TGP_W, OPP_RATIOS, taus)
    clipped = psu.margin_map(spec, WORKING, load.dc_w, GPU_TGP_W, OPP_RATIOS, taus, within_cem=True)
    rows = []
    for tau, a_line, b_line in zip(taus, free, clipped):
        at = replace(spec, opp_tau_s=tau)
        upper = psu.min_opp_ratio_for_excursions(at, psu.EXCURSION_TABLE)
        lower = psu.min_opp_ratio_for_excursions(at, LOWER_EXCURSION_TABLE)
        rows.append([
            MapCell(trips_per_hour=a, within_limit_trips_per_hour=b,
                    passes_excursion_test=k >= upper, passes_lower_test=k >= lower)
            for k, a, b in zip(OPP_RATIOS, a_line, b_line)
        ])
    return MarginMap(
        load_id=load.id,
        opp_percents=[round(k * 100.0) for k in OPP_RATIOS],
        filter_ms=list(FILTER_MS),
        rows=rows,
    )


def _log_steps(lo: float, hi: float, count: int) -> list[float]:
    return [lo * (hi / lo) ** (i / (count - 1)) for i in range(count)]


def envelope(option: Option, load: Load) -> Envelope:
    """Drawn for the least forgiving supply the guide allows: a 5 ms filter
    at the lowest trip point passing the lower column."""
    tau = ENVELOPE_FILTER_MS / 1000.0
    spec = supply_spec(option, opp_tau_s=tau)
    spec = replace(spec, opp_ratio=psu.min_opp_ratio_for_excursions(spec, LOWER_EXCURSION_TABLE))
    taus = _log_steps(0.00005, 0.2, 25)
    tolerance = psu.tolerance_envelope(spec, load.dc_w, GPU_TGP_W, taus)
    samples = psu.sample_spikes(spec, WORKING, load.dc_w, GPU_TGP_W, SAMPLE_COUNT, SAMPLE_SEED)

    def percent(a: float) -> float:
        return round((load.dc_w + GPU_TGP_W * (a - 1.0)) / option.rated_w * 100.0, 1)

    dots = [
        SpikeDot(ms=round(s.tau_s * 1000.0, 4), percent=percent(s.a), trips=s.trips,
                 over_card_limit=s.a > psu.cem_excursion_limit(s.tau_s))
        for s in samples
    ]
    return Envelope(
        load_id=load.id,
        filter_ms=ENVELOPE_FILTER_MS,
        opp_percent=round(spec.opp_ratio * 100.0, 1),
        tolerance=[
            EnvelopePoint(ms=round(t * 1000.0, 4), percent=round(e * 100.0, 1))
            for t, e in zip(taus, tolerance)
        ],
        card_limit=[
            EnvelopePoint(ms=round(t * 1000.0, 4), percent=percent(psu.cem_excursion_limit(t)))
            for t in taus
        ],
        intel_rows=[
            EnvelopePoint(ms=row.seconds * 1000.0, percent=row.percent)
            for row in LOWER_EXCURSION_TABLE
        ],
        spikes=dots,
        sampled_trips=sum(1 for d in dots if d.trips),
        sampled_over_card_limit=sum(1 for d in dots if d.over_card_limit),
    )


TITLE = "Will the 500 W supply trip on a spike"

INTRO = L(
    standard=(
        "The budget page counts steady watts and closes at 422 W of 500. A "
        "graphics card also draws short spikes above its rated power, a "
        "fraction of a millisecond to a few milliseconds long, and a supply "
        "protects itself by shutting down when a filtered reading of its "
        "output passes a trip point. Dell publishes neither the trip point "
        "nor the filter, so this page does not guess one. For each filter "
        "speed it takes the lowest trip point that would still pass Intel's "
        "published excursion test and asks how often spikes would trip it. "
        "The spike sizes are estimates, and the answer turns on one of them."
    ),
    novice=(
        "The budget page adds up power that flows steadily. A graphics card "
        "does not draw power steadily. Many times a second it gulps extra "
        "for a thousandth of a second or less. A power supply has a safety "
        "switch that turns the computer off if too much is drawn, and it is "
        "built to ignore very short gulps, because it averages what it sees "
        "over a few thousandths of a second. Whether a gulp switches the "
        "computer off depends on how big it is, how long it lasts, how busy "
        "the supply already is, and how the switch was set. Nobody "
        "publishes those settings for this supply. This page tries the "
        "least forgiving settings that Intel's rulebook for power supplies "
        "would allow, and counts how often the computer would switch off. "
        "How big the gulps are is our estimate."
    ),
    plain=(
        "The budget page adds up steady power. A graphics card also draws "
        "short spikes above its rating, lasting about a millisecond. A "
        "supply shuts down if a smoothed reading of its output goes too "
        "high, so short spikes can pass. The trip level and the smoothing "
        "time are not published for this supply. This page uses the lowest "
        "trip level that would still pass Intel's published test, for "
        "several smoothing times, and shows how often spikes would trip it. "
        "The spike sizes are estimates."
    ),
    technical=(
        "Steady power is the trace's subject; this is the fast part. Card "
        "excursions arrive as a Poisson process with log-normal peak ratio "
        "and duration, and over-power protection is a first-order filter on "
        "output power with a trip point. Trip point and time constant are "
        "unpublished, so each time constant is paired with the lowest trip "
        "point that survives each column of Intel's ATX12VO excursion "
        "table, and the single-spike trip rate is evaluated there, with and "
        "without the PCI-SIG ceiling on the card."
    ),
    expert=(
        "Poisson excursions (log-normal, estimated) into a first-order OPP "
        "filter. Trip point and time constant unpublished: evaluated at the "
        "lowest trip point passing each column of Intel's excursion table. "
        "Single-spike closed form, with and without the CEM ceiling."
    ),
)

LESSON = L(
    standard=(
        "For this card the answer turns on whether its spikes stay inside "
        "the ceiling PCI-SIG sets. A 180 W card may draw at most three "
        "times its rating, and only for 100 microseconds. If it obeys that, "
        "no single spike can trip any supply that passes either column of "
        "Intel's test, at either load: the rate is zero. The twin's "
        "own spike estimates carry no ceiling, and on those the least "
        "forgiving supply Intel allows would trip between about once in 19 "
        "hours and once in 2 hours at both limits, and less than once in "
        "1,700 hours while gaming. Every trip in that range comes from the "
        "tail of an assumed distribution, drawing spikes the card is not "
        "allowed to make."
    ),
    novice=(
        "There is a rule, written by the group that sets the standard for "
        "graphics card slots, about how big a gulp a card may take. A card "
        "like this one may take at most three times its normal power, and "
        "only for a ten-thousandth of a second. If the card keeps to that "
        "rule, then on this page's sums no single gulp can switch this "
        "computer off, whatever safety settings Intel's rulebook allows. "
        "The answer is never. Our own estimate of the gulps does not know "
        "about that rule, and now and then it imagines a gulp bigger than "
        "the rule allows. Counting those too, the least forgiving settings "
        "would switch the computer off somewhere between once in 19 hours "
        "and once in 2 hours with everything flat out, and far less often "
        "in a game. Those shutdowns come only from gulps the card should "
        "never take."
    ),
    plain=(
        "It depends on whether the card's spikes stay inside the limit "
        "PCI-SIG sets: at most three times the card's rating, for 100 "
        "microseconds. If they do, no single spike can trip a supply that "
        "passes Intel's test, and the rate is zero at both loads. The "
        "spike estimates used here have no such limit. With them, the least "
        "forgiving supply Intel allows would trip between once in 19 hours "
        "and once in 2 hours at both limits, and under once in 1,700 hours "
        "while gaming. All of those trips come from estimated spikes larger "
        "than the card is allowed to draw."
    ),
    technical=(
        "With excursions clipped at the PCI-SIG CEM ceiling (3 times "
        "sustained power to 100 microseconds, falling to 1 at one second), "
        "a 180 W card cannot move a filter from 422 W to any trip point at "
        "or above the lower column's minimum: single-spike rate zero. "
        "Unclipped log-normal estimates give 0.05 to 0.45 trips an hour "
        "along the lower column's frontier at 422 W and under 6e-4 at "
        "320 W. The whole rate is tail mass above the ceiling."
    ),
    expert=(
        "CEM-clipped: zero single-spike trips at any Intel-compliant trip "
        "point, both loads. Unclipped estimates: 0.05 to 0.45 per hour at "
        "422 W on the lower column's frontier, all of it tail above the "
        "ceiling."
    ),
)

CAVEAT = (
    "The rates count spikes one at a time. Spikes that overlap, or follow each "
    "other inside the filter's memory, add trips the formula does not see: "
    "about 1.2 times as many with a 5 ms filter in the case worked for this "
    "build in DellAlienwareArea51/spec_psu.md, and more with faster filters. A "
    "real protection circuit is not a single first-order filter, and a supply "
    "may limit peak current as well. Whether Dell's supply was tested to "
    "either column of Intel's table is not something Dell states. Read the "
    "figures as a margin, not as a promise about a machine."
)


def assumptions() -> list[SupplyAssumption]:
    return [
        SupplyAssumption(
            label="Card power",
            value=f"{GPU_TGP_W} W total graphics power; {GPU_REQUIRED_SYSTEM_W} W required system power",
            basis="NVIDIA's RTX 5060 Ti specifications.", url=NVIDIA_RTX_5060,
        ),
        SupplyAssumption(
            label="Excursions a supply must ride out",
            value=(
                "Over 450 W with the 16-pin connector: 120% for 100 ms, 160% for 10 ms, "
                "180% for 1 ms, 200% for 100 µs. At 450 W or less, or without it: "
                "110 / 135 / 145 / 150%"
            ),
            basis=(
                "Intel ATX12VO design guide 2.0, Table 3-3. This supply is over 450 W; "
                "whether it has the connector is not published, so both columns are shown."
            ),
            url=INTEL_EXCURSION,
        ),
        SupplyAssumption(
            label="What a card may draw",
            value="3 times its sustained power for up to 100 µs, falling to 1 time over one second",
            basis="PCI Express CEM 5.0, as reproduced in Intel's guide (Table 3-1).",
            url=INTEL_CARD_LIMITS,
        ),
        SupplyAssumption(
            label="Hold-up required", value=f"{psu.HOLD_UP_REQUIRED_MS:.0f} ms at full load",
            basis="Intel ATX12VO design guide 2.0.", url=INTEL_HOLD_UP,
        ),
        SupplyAssumption(
            label="Efficiency", value="Platinum: 90 / 92 / 89% at 20 / 50 / 100% load",
            basis="80 PLUS minimums at 115 V, joined by straight lines. A real unit does at least this well.",
            url=EIGHTY_PLUS,
        ),
        SupplyAssumption(
            label="Loads",
            value=f"{_BOTH.dc_load_w} W at both limits; {_GAME.dc_load_w} W in a game",
            basis="The budget trace's steps. The regulator efficiency and the 40 W for the rest are estimates.",
        ),
        SupplyAssumption(
            label="Spikes",
            value=(
                f"{WORKING.rate_hz:.0f} a second; peak {WORKING.a_median} times the card's rating "
                f"(median); length {WORKING.tau_median_s * 1000:.1f} ms (median)"
            ),
            basis="Estimate. No millisecond capture of this card was read. The pessimistic set uses 1.8 times.",
        ),
        SupplyAssumption(
            label="Trip point and filter",
            value="Not assumed: the lowest trip point passing Intel's test, for filters of 1 to 20 ms",
            basis="Unpublished. One first-order filter is a simplification.",
        ),
        SupplyAssumption(
            label="Bulk capacitor",
            value=(
                "The smallest that holds the full rating for 17 ms (390 V down to 300 V, "
                "95% DC-DC stage); a 390 µF part is shown beside it"
            ),
            basis="Estimate sized from Intel's requirement. No teardown was read.",
        ),
    ]


@lru_cache(maxsize=1)
def supply_response() -> SupplyResponse:
    return SupplyResponse(
        title=TITLE,
        intro=INTRO,
        lesson=LESSON,
        card_w=GPU_TGP_W,
        required_system_w=GPU_REQUIRED_SYSTEM_W,
        hold_up_required_ms=psu.HOLD_UP_REQUIRED_MS,
        target_trips_per_hour=TARGET_PER_H,
        loads=[SupplyLoad(id=l.id, name=l.name, dc_w=l.dc_w, note=l.note) for l in LOADS],
        options=[
            SupplyOption(
                id=o.id, name=o.name, rated_w=o.rated_w, tier=o.tier,
                dell_option=o.dell_option, note=o.note,
                bulk_uf=round(supply_spec(o).bulk_uf),
                loads=[load_row(o, load) for load in LOADS],
                margin_maps=[margin_map(o, load) for load in LOADS],
                envelopes=[envelope(o, load) for load in LOADS],
            )
            for o in OPTIONS
        ],
        assumptions=assumptions(),
        caveat=CAVEAT,
    )
