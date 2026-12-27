"""The power supply behind the connector: the peak a sustained limit allows.

The 600 W the sense pins state is a *sustained* figure: the average over any
one-second window (Intel's ATX 3.1 design guide, section 3.1, reproducing
PCIe CEM 5.1). The same section lets a card exceed it for microseconds to
milliseconds, and Igor's Lab measured a Founders Edition near 900 W for under
a millisecond. This module plays that instant against a supply.

A supply here is a rating, a list of ``(duration, multiple)`` excursion
allowances and an over-current point. Two of them, at the same rating:

* one that follows the guide's Table 3-3 (supplies over 450 W with a 12V-2x6
  connector): 200% of rating for 100 us, 180% for 1 ms, 160% for 10 ms, 120%
  for 100 ms, 100% without end;
* an older unit, an example and not a rule, with no allowance and a stated
  trip at 130% of rating.

The guide says what a supply must ride through. It does not say where a unit
trips: this twin counts anything outside a supply's figures as a trip, which
is the worst a buyer can rely on. The processor's and the rest of the PC's
watts, the older unit and its trip point are estimates.

Same purity rule as ``engine.py``: no IO, no clock, no randomness.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from .engine import (
    CARD_TGP_W,
    PIN_RATING_A,
    RAIL_VOLTS,
    above_limit,
    even_share_amps,
    pin_margin,
    simulate,
)
from .leveling import L
from .models import PsuRow, PsuState, PsuSupply, ScenarioInfo, SourceLink

# Estimates for the rest of the PC while a game runs, held flat through the
# card's peak (the processor has peaks of its own, which are not modelled).
PROCESSOR_W = 250
REST_W = 100

# Igor's Lab, Founders Edition: about 900 W for under a millisecond. The twin
# takes the whole millisecond, the longest the figure allows.
CARD_PEAK_W = 900
PEAK_US = 1_000
# The longer, lower figure from the same review, as SlashGear reports it.
CARD_LONG_PEAK_W = 738
LONG_PEAK_US = 10_000

# ATX 3.1 design guide, Table 3-3: supplies over 450 W with a 12V-2x6 socket.
ATX_ALLOWANCES: tuple[tuple[int, float], ...] = (
    (100, 2.0),
    (1_000, 1.8),
    (10_000, 1.6),
    (100_000, 1.2),
)
OLDER_TRIP_MULTIPLE = 1.3

AVERAGE_SYSTEM_W = CARD_TGP_W + PROCESSOR_W + REST_W  # 925
PEAK_SYSTEM_W = CARD_PEAK_W + PROCESSOR_W + REST_W  # 1250
# "Sized to the average": the next 50 W step that covers it.
SIZED_TO_AVERAGE_W = 50 * math.ceil(AVERAGE_SYSTEM_W / 50)  # 950
TABLE_RATINGS_W = (850, SIZED_TO_AVERAGE_W, 1000, 1200, 1600)

PSU_PHASE_ORDER = ["seated", "cabled", "power", "sense", "boot", "idle", "ramp", "full", "peak"]


class Supply(NamedTuple):
    id: str
    name: str
    rated_w: int
    allowances: tuple[tuple[int, float], ...]
    sustained_multiple: float  # what it gives without end
    over_current_multiple: float  # anything above this trips at once
    basis: str


def atx_supply(rated_w: int = SIZED_TO_AVERAGE_W) -> Supply:
    return Supply(
        "atx", "ATX 3.x supply", rated_w, ATX_ALLOWANCES, 1.0, ATX_ALLOWANCES[0][1],
        "Excursion figures: Intel's ATX 3.1 guide, Table 3-3. That it trips "
        "just outside them is this twin's assumption.",
    )


def older_supply(rated_w: int = SIZED_TO_AVERAGE_W) -> Supply:
    return Supply(
        "older", "Older supply, no excursion allowance", rated_w, (),
        OLDER_TRIP_MULTIPLE, OLDER_TRIP_MULTIPLE,
        "An assumed example: a stated trip at 130% of rating. Makers differ.",
    )


def allowed_multiple(supply: Supply, duration_us: int | None) -> float:
    """The multiple of its rating a supply gives for this long (None: without
    end). The first listed duration at least as long decides; past the last,
    only the sustained figure. A unit with no list has one figure for all."""
    if duration_us is None:
        return supply.sustained_multiple
    for listed_us, multiple in supply.allowances:
        if duration_us <= listed_us:
            return multiple
    return supply.sustained_multiple


def allowed_watts(supply: Supply, duration_us: int | None) -> int:
    return round(supply.rated_w * allowed_multiple(supply, duration_us))


def trips(supply: Supply, watts: int, duration_us: int | None) -> bool:
    """Outside the allowance for that long. Exactly at it rides through."""
    return watts > allowed_watts(supply, duration_us)


def shuts_down(supply: Supply, peak_w: int = PEAK_SYSTEM_W, duration_us: int = PEAK_US,
               average_w: int = AVERAGE_SYSTEM_W) -> bool:
    return trips(supply, average_w, None) or trips(supply, peak_w, duration_us)


def one_second_average(base_w: int, peak_w: int, duration_us: int) -> int:
    """The mean over a one-second window holding one peak on a flat base."""
    return round(base_w + (peak_w - base_w) * duration_us / 1_000_000)


def one_second_rms_amps(base_w: int, peak_w: int, duration_us: int) -> float:
    share = duration_us / 1_000_000
    base_a, peak_a = base_w / RAIL_VOLTS, peak_w / RAIL_VOLTS
    return round(math.sqrt((1 - share) * base_a**2 + share * peak_a**2), 2)


def supply_row(supply: Supply) -> PsuSupply:
    return PsuSupply(
        id=supply.id,
        name=supply.name,
        rated_watts=supply.rated_w,
        allowed_at_peak_watts=allowed_watts(supply, PEAK_US),
        over_current_watts=round(supply.rated_w * supply.over_current_multiple),
        basis=supply.basis,
    )


def psu_table() -> list[PsuRow]:
    rows = []
    for rated in TABLE_RATINGS_W:
        atx, old = atx_supply(rated), older_supply(rated)
        rows.append(PsuRow(
            rated_watts=rated,
            average_over_rating=AVERAGE_SYSTEM_W > rated,
            atx_allowed_watts=allowed_watts(atx, PEAK_US),
            atx_trips=shuts_down(atx),
            older_allowed_watts=allowed_watts(old, PEAK_US),
            older_trips=shuts_down(old),
            older_trips_on_long_peak=shuts_down(
                old, CARD_LONG_PEAK_W + PROCESSOR_W + REST_W, LONG_PEAK_US),
            fitted=rated == SIZED_TO_AVERAGE_W,
        ))
    return rows


def psu_note() -> str:
    atx, old = atx_supply(), older_supply()
    atx_w, old_w = allowed_watts(atx, PEAK_US), allowed_watts(old, PEAK_US)
    return L(
        standard=(
            f"Card {CARD_TGP_W} W plus processor {PROCESSOR_W} W and the rest "
            f"{REST_W} W (both estimates) is {AVERAGE_SYSTEM_W} W on average. "
            f"With the card at {CARD_PEAK_W} W the supply is asked for "
            f"{PEAK_SYSTEM_W} W. At {SIZED_TO_AVERAGE_W} W the ATX 3.x unit "
            f"may give {atx_w} W for 1 ms; the older one trips above {old_w} W. "
            "The sum assumes both estimates and the card's peak land together, "
            "so it is a bad case, not a forecast. Where a real older unit "
            "trips depends on its maker."
        ),
        novice=(
            f"Add it up: the card uses {CARD_TGP_W} watts, and this twin "
            f"guesses {PROCESSOR_W} watts for the processor and {REST_W} for "
            f"everything else, so {AVERAGE_SYSTEM_W} watts most of the time. "
            f"For a thousandth of a second the card can reach {CARD_PEAK_W} "
            f"watts, and then the whole PC wants {PEAK_SYSTEM_W}. A newer "
            f"{SIZED_TO_AVERAGE_W}-watt supply is built to give up to {atx_w} "
            f"watts for that long. The older example switches off above {old_w}. "
            "The processor figure and the older supply are guesses, and real "
            "older supplies differ from one maker to the next."
        ),
        expert=(
            f"{CARD_TGP_W}+{PROCESSOR_W}+{REST_W} = {AVERAGE_SYSTEM_W} W average, "
            f"{PEAK_SYSTEM_W} W peak (CPU/ROP estimated, coincident). "
            f"{SIZED_TO_AVERAGE_W} W: ATX 3.x {atx_w} W at 1 ms, older "
            f"(assumed 130% OCP) {old_w} W."
        ),
    )


# --- the two scenarios ------------------------------------------------------

_INTEL = SourceLink(
    label=(
        "Intel — ATX 3.1 design guide, rev. 2.1a: Table 3-1 card excursion "
        "limits, Table 3-3 supply excursions, sustained power as a 1 s average"
    ),
    url="https://cdrdv2-public.intel.com/336521/336521_Rev2p1a.pdf",
)
_IGOR = SourceLink(
    label=(
        "Igor's Lab — RTX 5090 Founders Edition review, power page: peaks up "
        "to 900 W (in German)"
    ),
    url="https://www.igorslab.de/nvidia-geforce-rtx-5090-founders-edition-im-test-das-600-watt-kraftpaket-im-gaming-und-labortest/14/",
)
_SLASHGEAR = SourceLink(
    label=(
        "SlashGear — Igor's Lab's RTX 5090 figures: 738 W for up to 10 ms, "
        "901.1 W under 1 ms"
    ),
    url="https://www.slashgear.com/1902896/rtx-5090-how-much-power-can-pull-nvidia-geforce-gpu",
)

_BASIS = (
    "Documented: the 600 W limit is a one-second average and the ATX 3.1 "
    "guide's excursion figures (Intel); about 900 W for under a millisecond "
    "(Igor's Lab). Estimated: 250 W for the processor, 100 W for the rest, "
    "the older supply and its 130% trip. The card's figure does not mean the "
    "connector is harmed, and nothing here says it is."
)

RIDE_ID = "psu-rides-through"
TRIP_ID = "psu-trip"

RIDE_INFO = ScenarioInfo(
    id=RIDE_ID,
    name="The peak, on an ATX 3.x supply",
    summary=(
        f"A {SIZED_TO_AVERAGE_W} W supply built to the excursion table rides "
        f"through a {PEAK_SYSTEM_W} W instant. The sustained watts above the "
        "sensed limit stay at 0."
    ),
    hero_metric="sustained watts above the sensed limit",
    basis=_BASIS,
    sources=[_INTEL, _IGOR, _SLASHGEAR],
)

TRIP_INFO = ScenarioInfo(
    id=TRIP_ID,
    name="The peak, on an older supply",
    summary=(
        f"The same {SIZED_TO_AVERAGE_W} W rating with no excursion allowance: "
        f"the {PEAK_SYSTEM_W} W instant passes its trip point and the PC "
        "switches off, with the sustained figure still under the limit."
    ),
    hero_metric="sustained watts above the sensed limit",
    basis=_BASIS,
    sources=[_INTEL, _IGOR, _SLASHGEAR],
)

SUPPLIES = {RIDE_ID: atx_supply(), TRIP_ID: older_supply()}
SCENARIO_INFOS = {RIDE_ID: RIDE_INFO, TRIP_ID: TRIP_INFO}


def _extend(base: dict, supply: Supply, **changes) -> PsuState:
    data = dict(
        base,
        supply_id=supply.id,
        system_watts=None,
        supply_allowed_watts=None,
        peak_duration_micros=0,
        connector_sustained_watts=base["connector_watts"],
        connector_rms_amps=base["connector_amps"],
        instant_watts_above_limit=0,
        supply_tripped=False,
        restart_needed=False,
        failed_regions=[],
    )
    data.update(changes)
    return PsuState(**data)


def simulate_psu(scenario_id: str) -> list[PsuState]:
    """The power trace up to full power, then one millisecond against one of
    the two supplies."""
    supply = SUPPLIES[scenario_id]
    happy = simulate()
    upto = next(i for i, s in enumerate(happy) if s.phase == "full")
    states = [_extend(s.model_dump(), supply) for s in happy[:upto]]
    full = happy[upto].model_dump()
    states.append(_extend(
        full, supply,
        system_watts=AVERAGE_SYSTEM_W,
        supply_allowed_watts=allowed_watts(supply, None),
    ))

    limit = full["active_limit_watts"]
    slot = full["slot_watts"]
    conn = CARD_PEAK_W - slot
    sustained = one_second_average(full["connector_watts"], conn, PEAK_US)
    extra = CARD_PEAK_W - full["card_watts"]
    extra_loss = extra // 10
    rms = one_second_rms_amps(full["connector_watts"], conn, PEAK_US)
    peak = dict(
        full,
        step=upto + 1,
        phase="peak",
        label="One millisecond near 900 W",
        description=L(
            standard=(
                f"For {PEAK_US:,} µs the card draws {CARD_PEAK_W} W: {slot} W "
                f"from the slot and {conn} W through the connector, "
                f"{above_limit(conn, limit)} W over the {limit} W the sense "
                "pins stated. That limit is a sustained one, the average over "
                f"any 1 s window, and that average is {sustained} W, so the "
                "sustained watts above the limit are still 0. The guide lets "
                "a card reach 2.5 times its sustained power for this long. "
                f"The supply is asked for {PEAK_SYSTEM_W} W."
            ),
            novice=(
                "A graphics card does not draw power smoothly. For a "
                f"thousandth of a second this one takes about {CARD_PEAK_W} "
                f"watts, {conn} of them through the cable, which is more than "
                f"the {limit} the two small pins announced. That is allowed: "
                f"the {limit} watts is an average over a whole second, and "
                f"averaged that way the cable carries {sustained} watts. So "
                "the counter of sustained watts over the limit stays at zero. "
                "The power supply has no second to average over. It has to "
                f"deliver {PEAK_SYSTEM_W} watts to the whole PC right now."
            ),
            plain=(
                f"A burst of {PEAK_US:,} millionths of a second: the card takes "
                f"{CARD_PEAK_W} W, {conn} W of it through the connector. The "
                f"{limit} W limit is an average over one second, and the "
                f"one-second average is {sustained} W, so the sustained excess "
                "is 0 W. The power supply has to deliver the burst as it "
                f"happens: {PEAK_SYSTEM_W} W for the whole PC."
            ),
            technical=(
                f"{PEAK_US:,} µs excursion: card {CARD_PEAK_W} W, connector "
                f"{conn} W instantaneous, {sustained} W 1 s average against "
                f"{limit} W; current {rms} A RMS over 1 s against the guide's "
                f"55 A. System instantaneous {PEAK_SYSTEM_W} W."
            ),
            expert=(
                f"1 ms: {conn} W instant, {sustained} W sustained vs {limit}. "
                f"Supply sees {PEAK_SYSTEM_W} W."
            ),
        ),
        card_watts=CARD_PEAK_W,
        connector_watts=conn,
        gpu_watts=full["gpu_watts"] + extra - extra_loss,
        regulator_loss_watts=full["regulator_loss_watts"] + extra_loss,
        headroom_watts=limit - sustained,
        watts_drawn_above_sensed_limit=above_limit(sustained, limit),
        connector_amps=round(conn / RAIL_VOLTS, 2),
        even_share_pin_amps=even_share_amps(conn),
        pin_margin=pin_margin(conn),
        cycle_cost=3,
    )
    peak_kw = dict(
        system_watts=PEAK_SYSTEM_W,
        supply_allowed_watts=allowed_watts(supply, PEAK_US),
        peak_duration_micros=PEAK_US,
        connector_sustained_watts=sustained,
        connector_rms_amps=rms,
        instant_watts_above_limit=above_limit(conn, limit),
    )
    states.append(_extend(peak, supply, **peak_kw))

    allowed = allowed_watts(supply, PEAK_US)
    if shuts_down(supply):
        states.append(_extend(
            dict(
                full,
                step=upto + 2,
                phase="trip",
                label="The supply trips and the PC is off",
                description=L(
                    standard=(
                        f"The supply was asked for {PEAK_SYSTEM_W} W and this "
                        f"{supply.rated_w} W unit trips above {allowed} W, so "
                        "it shuts down and stays down. Every rail is at 0 W, "
                        "the card has lost the sense code and the limit in "
                        "force is 0. The PC needs a restart. The connector "
                        "never passed its sustained limit: the average was "
                        "fine and the instant was not."
                    ),
                    novice=(
                        "The power supply was asked for more than it can give, "
                        f"even for an instant: {PEAK_SYSTEM_W} watts, when it "
                        f"switches off above {allowed}. So it switches off. "
                        "The screen goes black, the card draws nothing and "
                        "forgets what the two small pins told it, and someone "
                        "has to start the PC again. On average nothing was "
                        "over any limit, which is what makes this fault hard "
                        "to guess."
                    ),
                    plain=(
                        f"{PEAK_SYSTEM_W} W is more than the {allowed} W at "
                        "which this older supply protects itself, so it cuts "
                        "all power. The card reads no sense code, the limit is "
                        "0 and the PC must be restarted. The sustained draw "
                        "had stayed under every limit."
                    ),
                    technical=(
                        f"Protection latches: {PEAK_SYSTEM_W} W > {allowed} W "
                        "(assumed 130% trip). All rails 0 W, sense unread, "
                        "limit in force 0, restart required. Sustained "
                        "connector draw never exceeded the limit."
                    ),
                    expert=(
                        f"{PEAK_SYSTEM_W} > {allowed} W: latch off. All 0 W; "
                        "sustained figure was compliant."
                    ),
                ),
                active_regions=[],
                sense_pins_read=False,
                sense_code="unread",
                sensed_limit_watts=0,
                active_limit_watts=0,
                slot_watts=0,
                connector_watts=0,
                card_watts=0,
                gpu_watts=0,
                memory_watts=0,
                regulator_loss_watts=0,
                rest_watts=0,
                headroom_watts=0,
                watts_drawn_above_sensed_limit=0,
                connector_amps=0.0,
                even_share_pin_amps=0.0,
                pin_margin=0.0,
                cycle_cost=2,
            ),
            supply,
            system_watts=0,
            supply_allowed_watts=0,
            supply_tripped=True,
            restart_needed=True,
            failed_regions=["psu"],
        ))
    else:
        states.append(_extend(
            dict(
                full,
                step=upto + 2,
                phase="ride",
                label="The supply rides through",
                description=L(
                    standard=(
                        f"This {supply.rated_w} W unit follows the excursion "
                        f"table: for 1 ms it must give {allowed} W, and it was "
                        f"asked for {PEAK_SYSTEM_W} W. The burst ends, the "
                        f"card is back at {full['card_watts']} W and the game "
                        "does not notice. The sense code and the limit never "
                        "changed, and the sustained watts above it are still 0."
                    ),
                    novice=(
                        "This newer power supply is built for exactly these "
                        "bursts: for a thousandth of a second it can give "
                        f"{allowed} watts, and it was asked for "
                        f"{PEAK_SYSTEM_W}. The burst passes, the card goes "
                        f"back to {full['card_watts']} watts and the person "
                        "playing sees nothing. Averaged over a second, the "
                        "cable stayed under its limit the whole time."
                    ),
                    plain=(
                        f"The supply may be asked for {allowed} W for this "
                        f"long, so {PEAK_SYSTEM_W} W is inside what it was "
                        "built for. The card returns to "
                        f"{full['card_watts']} W. The limit never changed and "
                        "the sustained excess is 0 W."
                    ),
                    technical=(
                        f"{PEAK_SYSTEM_W} W against a 180% / 1 ms allowance of "
                        f"{allowed} W: no protection event. Back to "
                        f"{full['card_watts']} W; sustained excess 0."
                    ),
                    expert=(
                        f"{PEAK_SYSTEM_W} < {allowed} W at 1 ms: rides. "
                        "Sustained excess 0."
                    ),
                ),
                cycle_cost=1,
            ),
            supply,
            system_watts=AVERAGE_SYSTEM_W,
            supply_allowed_watts=allowed_watts(supply, None),
        ))
    return states
