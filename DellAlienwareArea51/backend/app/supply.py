"""Will the supply trip on the card's millisecond spikes (DCI-333).

The session trace is a heat ledger of steady watts. This module asks a
question on a faster clock: a graphics card draws spikes above its rated
power for fractions of a millisecond to a few milliseconds, and a supply's
over-power protection trips on a filtered value. Whether this build shuts
down under a spike depends on how hard the supply is already loaded, where
its trip point is and how fast its filter is. The arithmetic is
``twinkit.psu``; this file holds the Area-51's figures and the read-out.

It is opt-in and separate: ``GET /api/supply``. The trace, its goldens and
everything the tour quotes are unchanged.

What is published, read on 2026-12-19:

- Dell's two supply options (850 W 80 PLUS Gold, 1,500 W 80 PLUS Platinum,
  both ATX12VO) are the anatomy's, from Dell's product page.
- NVIDIA gives the GeForce RTX 5090 a total graphics power of 575 W and a
  required system power of 1,000 W.
- Intel's ATX12VO design guide (revision 2.0) requires a supply over 450 W
  with the 16-pin connector to ride out 120 % of its rating for 100 ms, 160 %
  for 10 ms, 180 % for 1 ms and 200 % for 100 microseconds, and to hold its
  output for 17 ms after the mains stops at full load. It also reproduces
  PCI-SIG's limit on what a card may draw.
- The 80 PLUS efficiency points.

What is not: the supply's trip point, its filter, its bulk capacitor, and any
measurement of this card's spikes. Those are estimates. Because the trip
point and filter are unknown, the read-out does not pick one. For each filter
speed it takes the **lowest trip point that would still pass Intel's
excursion test** and reports the trip rate there: the worst supply the guide
allows. Whether Dell's supplies were tested to the guide's excursion rows is
not something Dell states.
"""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import NamedTuple

from twinkit import psu
from twinkit.models import CamelModel

from .engine import CPU_PPT_W, CPU_TDP_W, GPU_PEAK_W, PEAK_HEAT_W, REST_PEAK_W
from .leveling import L

NVIDIA_RTX_5090 = "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/"
INTEL_EXCURSION = "https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/psu-power-excursion/"
INTEL_CARD_LIMITS = "https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/pcie-add-in-card-power-excursions/"
INTEL_HOLD_UP = "https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/voltage-hold-up-time-required/"
EIGHTY_PLUS = "https://en.wikipedia.org/wiki/80_Plus"

# NVIDIA's "Required System Power" for the RTX 5090, in watts.
REQUIRED_SYSTEM_W = 1000

# Spike statistics (estimates; no capture of this card was read). A spike's
# peak is a multiple of the card's 575 W, its length is in seconds, and both
# are log-normal. The pessimistic set is the warning case. Every rate on
# this page clips a spike at the most PCI-SIG lets a card draw for its length
# (``within_cem``): the card is taken to obey the specification.
WORKING = psu.SpikeStats(
    rate_hz=20.0, a_median=1.4, a_sigma=0.15, tau_median_s=0.0005, tau_sigma=1.0,
    source="estimate",
)
PESSIMISTIC = psu.SpikeStats(
    rate_hz=20.0, a_median=1.8, a_sigma=0.25, tau_median_s=0.0005, tau_sigma=1.0,
    source="estimate",
)

# The bulk capacitor's working voltage, the converter's dropout and the DC-DC
# stage's efficiency (estimates, typical of an active-PFC supply).
V_BULK, V_MIN, DC_EFF = 390.0, 300.0, 0.95

FILTER_MS: tuple[float, ...] = (1.0, 2.0, 5.0, 10.0, 20.0)
OPP_RATIOS: tuple[float, ...] = (1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.8, 2.0)
TARGET_PER_H = 1e-4            # one trip in 10,000 hours
ENVELOPE_FILTER_MS = 5.0       # the filter the envelope chart is drawn for
SAMPLE_SEED, SAMPLE_COUNT = 333, 240


class Option(NamedTuple):
    id: str
    name: str
    rated_w: float
    tier: str
    dell_option: bool
    note: str


OPTIONS: tuple[Option, ...] = (
    Option(
        "gold-850", "850 W 80 PLUS Gold", 850.0, "gold", True,
        "One of Dell's two supplies for this chassis. It is under the 1,000 W "
        "NVIDIA asks for with this card; which supply Dell fits with the "
        "RTX 5090 was not read.",
    ),
    Option(
        "reference-1000", "1,000 W (NVIDIA's required system power)", 1000.0, "gold", False,
        "Not a Dell option. The size NVIDIA's page asks for, given the Gold "
        "efficiency points so it can be compared.",
    ),
    Option(
        "platinum-1500", "1,500 W 80 PLUS Platinum", 1500.0, "platinum", True,
        "Dell's larger supply for this chassis.",
    ),
)


class Load(NamedTuple):
    id: str
    name: str
    dc_w: float
    note: str


LOADS: tuple[Load, ...] = (
    Load(
        "session-peak", "The session's peak step",
        float(CPU_TDP_W + GPU_PEAK_W + REST_PEAK_W),
        f"{CPU_TDP_W} W processor, {GPU_PEAK_W} W card, {REST_PEAK_W} W for the rest: "
        "the trace's peak, taken as the supply's DC load.",
    ),
    Load(
        "both-limits", "Processor and card at their limits",
        float(CPU_PPT_W + GPU_PEAK_W + REST_PEAK_W),
        f"{CPU_PPT_W} W at the socket and {GPU_PEAK_W} W at the card together, "
        "which the session never plays.",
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
    """For one filter speed: the lowest trip point that passes Intel's
    excursion test, and how often the working spikes would trip it."""

    filter_ms: float
    min_opp_percent: float
    trips_per_hour: float
    pessimistic_trips_per_hour: float


class SupplyLoadRow(CamelModel):
    load_id: str
    dc_w: float
    load_percent: float
    wall_w: float
    heat_w: float
    efficiency_percent: float
    hold_up_ms: float
    frontier: list[FrontierPoint]
    worst_trips_per_hour: float       # the largest along the frontier
    best_trips_per_hour: float        # the smallest along the frontier
    # The trip point that keeps single-spike trips under one in 10,000 hours
    # with the chart's filter, as a percent of the rating; never shown under
    # 100, since a supply does not trip below its own rating.
    opp_percent_for_target: float


class MapCell(CamelModel):
    trips_per_hour: float
    passes_excursion_test: bool


class MarginMap(CamelModel):
    load_id: str
    opp_percents: list[float]
    filter_ms: list[float]
    rows: list[list[MapCell]]         # one row per filter speed


class EnvelopePoint(CamelModel):
    ms: float
    percent: float                    # of the supply's rating


class SpikeDot(CamelModel):
    ms: float
    percent: float                    # total output during the spike, of the rating
    trips: bool


class Envelope(CamelModel):
    load_id: str
    filter_ms: float
    opp_percent: float
    tolerance: list[EnvelopePoint]    # what one spike may reach before it trips
    card_limit: list[EnvelopePoint]   # the most PCI-SIG lets the card draw
    intel_rows: list[EnvelopePoint]   # the excursions Intel's test applies
    spikes: list[SpikeDot]
    sampled_trips: int


class SupplyOption(CamelModel):
    id: str
    name: str
    rated_w: float
    tier: str
    dell_option: bool
    note: str
    bulk_uf: float
    loads: list[SupplyLoadRow]
    margin_map: MarginMap
    envelope: Envelope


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
    trace_heat_w: int
    trace_rest_w: int


# --- the read-out ------------------------------------------------------------

def frontier(option: Option, load: Load) -> list[FrontierPoint]:
    out = []
    for ms in FILTER_MS:
        spec = supply_spec(option, opp_tau_s=ms / 1000.0)
        k = psu.min_opp_ratio_for_excursions(spec)
        at = replace(spec, opp_ratio=k)
        out.append(FrontierPoint(
            filter_ms=ms,
            min_opp_percent=round(k * 100.0, 1),
            trips_per_hour=psu.trip_rate_per_hour(
                at, WORKING, load.dc_w, GPU_PEAK_W, within_cem=True),
            pessimistic_trips_per_hour=psu.trip_rate_per_hour(
                at, PESSIMISTIC, load.dc_w, GPU_PEAK_W, within_cem=True),
        ))
    return out


def load_row(option: Option, load: Load) -> SupplyLoadRow:
    spec = supply_spec(option, opp_tau_s=ENVELOPE_FILTER_MS / 1000.0)
    wall, heat = psu.wall_and_heat(spec, load.dc_w)
    points = frontier(option, load)
    rates = [p.trips_per_hour for p in points]
    return SupplyLoadRow(
        load_id=load.id,
        dc_w=load.dc_w,
        load_percent=round(load.dc_w / option.rated_w * 100.0, 1),
        wall_w=round(wall, 1),
        heat_w=round(heat, 1),
        efficiency_percent=round(psu.efficiency_percent(option.tier, load.dc_w / option.rated_w), 2),
        hold_up_ms=round(psu.hold_up_ms(spec, load.dc_w), 1),
        frontier=points,
        worst_trips_per_hour=max(rates),
        best_trips_per_hour=min(rates),
        opp_percent_for_target=round(max(
            100.0,
            psu.min_opp_ratio(spec, WORKING, load.dc_w, GPU_PEAK_W, TARGET_PER_H, within_cem=True)
            * 100.0), 1),
    )


def margin_map(option: Option, load: Load) -> MarginMap:
    spec = supply_spec(option)
    taus = [ms / 1000.0 for ms in FILTER_MS]
    rates = psu.margin_map(spec, WORKING, load.dc_w, GPU_PEAK_W, OPP_RATIOS, taus, within_cem=True)
    rows = []
    for tau, line in zip(taus, rates):
        floor = psu.min_opp_ratio_for_excursions(replace(spec, opp_tau_s=tau))
        rows.append([
            MapCell(trips_per_hour=rate, passes_excursion_test=k >= floor)
            for k, rate in zip(OPP_RATIOS, line)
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
    tau = ENVELOPE_FILTER_MS / 1000.0
    spec = supply_spec(option, opp_tau_s=tau)
    spec = replace(spec, opp_ratio=psu.min_opp_ratio_for_excursions(spec))
    taus = _log_steps(0.00005, 0.2, 25)
    tolerance = psu.tolerance_envelope(spec, load.dc_w, GPU_PEAK_W, taus)
    samples = psu.sample_spikes(spec, WORKING, load.dc_w, GPU_PEAK_W, SAMPLE_COUNT, SAMPLE_SEED,
                                within_cem=True)
    return Envelope(
        load_id=load.id,
        filter_ms=ENVELOPE_FILTER_MS,
        opp_percent=round(spec.opp_ratio * 100.0, 1),
        tolerance=[
            EnvelopePoint(ms=round(t * 1000.0, 4), percent=round(e * 100.0, 1))
            for t, e in zip(taus, tolerance)
        ],
        card_limit=[
            EnvelopePoint(
                ms=round(t * 1000.0, 4),
                percent=round(
                    (load.dc_w + GPU_PEAK_W * (psu.cem_excursion_limit(t) - 1.0)) / option.rated_w * 100.0, 1),
            )
            for t in taus
        ],
        intel_rows=[
            EnvelopePoint(ms=row.seconds * 1000.0, percent=row.percent)
            for row in psu.EXCURSION_TABLE
        ],
        spikes=[
            SpikeDot(
                ms=round(s.tau_s * 1000.0, 4),
                percent=round((load.dc_w + GPU_PEAK_W * (s.a - 1.0)) / option.rated_w * 100.0, 1),
                trips=s.trips,
            )
            for s in samples
        ],
        sampled_trips=sum(1 for s in samples if s.trips),
    )


TITLE = "Will the supply trip on a spike"

INTRO = L(
    standard=(
        "The airflow session counts steady watts. A graphics card also draws "
        "short spikes above its rated power, a fraction of a millisecond to a "
        "few milliseconds long, and a power supply protects itself by "
        "shutting down when a filtered reading of its output passes a trip "
        "point. Neither Dell nor anyone else publishes that trip point or "
        "how fast the filter is, so this page does not guess one. For each "
        "filter speed it takes the lowest trip point that would still pass "
        "Intel's published excursion test, and shows how often spikes of an "
        "assumed size would trip it. The spike sizes are estimates."
    ),
    novice=(
        "A graphics card does not draw power smoothly. Many times a second "
        "it gulps extra power for a thousandth of a second or less. A power "
        "supply has a safety switch that turns everything off if too much "
        "power is drawn, and it is built to ignore very short gulps, because "
        "it averages what it sees over a few thousandths of a second. So "
        "whether a gulp turns the PC off depends on how big it is, how long "
        "it lasts, how busy the supply already is, and how the safety switch "
        "was set. Nobody publishes those settings. This page tries the "
        "least forgiving settings that Intel's rulebook for power supplies "
        "would still allow, and counts how often the PC would switch off. "
        "The sizes of the gulps are our estimates."
    ),
    plain=(
        "The airflow page adds up steady power. A graphics card also draws "
        "short spikes above its rating, lasting about a millisecond. A power "
        "supply shuts down if its output stays too high for too long, and "
        "it judges that from a smoothed reading, so short spikes can pass. "
        "The trip level and the smoothing time are not published for any "
        "desktop supply. This page uses the lowest trip level that would "
        "still pass Intel's published test, for several smoothing times, and "
        "shows how often spikes would trip it. The spike sizes are estimates."
    ),
    technical=(
        "Steady power is the trace's subject; this is the fast part. Card "
        "excursions arrive as a Poisson process with log-normal peak ratio "
        "and duration, and over-power protection is a first-order filter on "
        "output power with a trip point. Trip point and time constant are "
        "unpublished, so each filter time constant is paired with the lowest "
        "trip point that survives the excursion rows of Intel's ATX12VO "
        "guide, and the single-spike trip rate is evaluated there. Spike "
        "statistics are estimates."
    ),
    expert=(
        "Poisson excursions (log-normal ratio and duration, estimated) into "
        "a first-order OPP filter. Trip point and time constant unpublished: "
        "evaluated on the lowest trip point passing Intel's ATX12VO "
        "excursion rows, per time constant. Single-spike closed form."
    ),
)

LESSON = L(
    standard=(
        "Supply size decides it. At 1,000 W, the size NVIDIA asks for with "
        "this card, a supply that passes Intel's test cannot be tripped by "
        "any single spike the card is allowed to draw, and the same holds "
        "at 1,500 W with room to spare. The 850 W supply is at 91% of its "
        "rating at the session's peak, and on the least forgiving settings "
        "Intel allows it would trip between 2 and 27 times an hour on these "
        "spike estimates. A slower filter or a higher trip point removes "
        "those trips, which is why the answer is drawn as a map and not one "
        "number."
    ),
    novice=(
        "The size of the power supply settles it. NVIDIA says this card "
        "needs a 1,000 watt supply. On this page's sums, a 1,000 watt supply "
        "that passes Intel's test cannot be switched off by any one surge "
        "the card is allowed to make, and the 1,500 watt supply has even "
        "more room. The 850 watt supply is different. With the game running "
        "flat out it is already at nine tenths of its limit, so a big surge "
        "can push it over, and on the least forgiving safety settings it "
        "would switch the PC off between 2 and 27 times an hour. More "
        "forgiving settings make those shutdowns go away, which is why the "
        "page shows a grid of settings and not a single answer."
    ),
    plain=(
        "The supply's size decides it. A 1,000 W supply, the size NVIDIA "
        "asks for, cannot be tripped by one allowed spike if it passes "
        "Intel's test, and neither can the 1,500 W one. The 850 W supply is "
        "at 91% of its rating at the session's peak. On the least forgiving "
        "settings Intel allows it would trip 2 to 27 times an hour with the "
        "spikes assumed here. A higher trip level or more smoothing removes "
        "the trips, so the page shows a grid, not one number."
    ),
    technical=(
        "Headroom over the base load sets the rate. At 1,000 W (NVIDIA's "
        "required system power) and at 1,500 W, the tolerance envelope of a "
        "minimum-compliant supply lies above the PCI-SIG excursion ceiling "
        "for a 575 W card at every duration, so the single-spike rate is "
        "zero. At 850 W, 91% loaded at the session peak, the envelope dips "
        "under the ceiling and the minimum-compliant settings give 2 to 27 "
        "trips an hour. The rate moves by orders of magnitude with trip "
        "point and time constant, hence a map."
    ),
    expert=(
        "1,000 W and 1,500 W: minimum-compliant envelope clears the PCI-SIG "
        "ceiling at all durations, single-spike rate zero. 850 W at 91% "
        "load: envelope under the ceiling, 2 to 27 per hour at "
        "minimum-compliant settings. Orders of magnitude in either "
        "unpublished setting, so read the map."
    ),
)

CAVEAT = (
    "The rates count spikes one at a time. Spikes that overlap, or follow each "
    "other inside the filter's memory, add trips the formula does not see: "
    "about 1.7 times as many with a 1 ms filter in the worked case in "
    "spec_psu.md, and fewer with slower filters. A real protection circuit is "
    "not a single first-order filter, and a supply may limit peak current as "
    "well. Read the figures as a margin, not as a promise about a machine."
)


def assumptions() -> list[SupplyAssumption]:
    return [
        SupplyAssumption(
            label="Card power", value=f"{GPU_PEAK_W} W total graphics power; {REQUIRED_SYSTEM_W:,} W required system power",
            basis="NVIDIA's RTX 5090 specifications.", url=NVIDIA_RTX_5090,
        ),
        SupplyAssumption(
            label="Excursions a supply must ride out",
            value="120% for 100 ms, 160% for 10 ms, 180% for 1 ms, 200% for 100 µs",
            basis="Intel ATX12VO design guide 2.0, Table 3-3, supplies over 450 W with the 16-pin connector.",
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
            label="Efficiency", value="Gold 87 / 90 / 87%, Platinum 90 / 92 / 89% at 20 / 50 / 100% load",
            basis="80 PLUS minimums at 115 V, joined by straight lines. A real unit does at least this well.",
            url=EIGHTY_PLUS,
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
            basis="Unpublished for both supplies. One first-order filter is a simplification.",
        ),
        SupplyAssumption(
            label="Bulk capacitor",
            value="The smallest that holds the full rating for 17 ms (390 V down to 300 V, 95% DC-DC stage)",
            basis="Estimate sized from Intel's requirement.",
        ),
    ]


@lru_cache(maxsize=1)
def supply_response() -> SupplyResponse:
    peak = LOADS[0]
    return SupplyResponse(
        title=TITLE,
        intro=INTRO,
        lesson=LESSON,
        card_w=GPU_PEAK_W,
        required_system_w=REQUIRED_SYSTEM_W,
        hold_up_required_ms=psu.HOLD_UP_REQUIRED_MS,
        target_trips_per_hour=TARGET_PER_H,
        loads=[SupplyLoad(id=l.id, name=l.name, dc_w=l.dc_w, note=l.note) for l in LOADS],
        options=[
            SupplyOption(
                id=o.id, name=o.name, rated_w=o.rated_w, tier=o.tier,
                dell_option=o.dell_option, note=o.note,
                bulk_uf=round(supply_spec(o).bulk_uf),
                loads=[load_row(o, load) for load in LOADS],
                margin_map=margin_map(o, peak),
                envelope=envelope(o, peak),
            )
            for o in OPTIONS
        ],
        assumptions=assumptions(),
        caveat=CAVEAT,
        trace_heat_w=PEAK_HEAT_W,
        trace_rest_w=REST_PEAK_W,
    )
