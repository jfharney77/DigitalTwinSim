"""Timing-loss scenarios for the XR8720t twin (DCI-144).

``engine.simulate()`` is the bring-up that ends with three sectors on air.
This module plays what happens an hour later, when the sled loses its time
source, as a second pure trace over the same ``CellSiteState`` model. The
first nine steps are the bring-up's, unchanged; the outage is appended.

**timing-loss.** The sled carries the optional timing module, whose
oven-controlled crystal (OCXO) is the holdover. PTP is lost first and SyncE
keeps arriving, so the sled keeps the network's frequency and its time error
barely moves for two hours. Then SyncE goes too and the oscillator is alone.
The closed form in ``holdover.py`` gives it about 13.7 hours before the error
reaches the 1.5 us budget; the source returns at ten hours, and the sectors
never leave the air.

**timing-loss-tcxo.** The counterfactual: the same outage on a sled without
the module, running on a plain temperature-compensated crystal. The SyncE
hours are the same (frequency is most of the battle, whichever crystal is
fitted). Once SyncE goes, the crystal has about 20 minutes; the sled mutes
its carriers when the error reaches the budget and they come back only when
the source returns and the clock relocks.

``unsynced_sectors`` stays 0 on every step of both, by construction: the sled
mutes before it would transmit outside the budget. Hours, wattages and the
outage timeline are illustrative; the oscillator figures are estimates
(``holdover.py``); the budget is read from public summaries of ITU-T G.8271
and 3GPP TS 38.133.
"""

from __future__ import annotations

from math import floor

from .engine import simulate, unsynced_sectors
from .holdover import (
    BUDGET_SOURCE,
    OCXO,
    RATING_URL,
    TCXO,
    TDD_BUDGET_S,
    X0_S,
    Oscillator,
    holdover_s,
    time_error_s,
)
from .leveling import L
from .models import CellSiteState, ScenarioInfo, SourceLink

BASELINE = "baseline"
TIMING_LOSS = "timing-loss"
TIMING_LOSS_TCXO = "timing-loss-tcxo"

#: Illustrative outage timeline, seconds.
ON_AIR_BEFORE_LOSS_S = 3_600      # an hour on air before PTP fails
SYNCE_ONLY_S = 7_200              # two hours with SyncE still arriving
SYNCE_LOSS_GAP_S = 60             # then SyncE goes too
FREE_RUN_UNTIL_RESTORE_S = 36_000  # the source returns ten hours later
RELOCK_S = 300                    # and the clock relocks, as at bring-up
OCXO_LATE_LOOK_S = 28_800         # the OCXO sled, eight hours into free-run

BUDGET_NS = TDD_BUDGET_S * 1e9

SOURCES = [
    SourceLink(
        label="Calnex: ITU-T G.8271 one-page summary (accuracy level 4, "
        "1.5 us, for LTE-TDD and NR TDD); the Recommendation itself was "
        "not read",
        url="https://calnexsolutions.atlassian.net/wiki/spaces/GDW/pages/9437354",
    ),
    SourceLink(
        label="Ericsson Technology Review, 5G synchronization requirements "
        "and solutions (3GPP's 3 us cell phase synchronization, +/-1.5 us on "
        "the radio interface, holdover of a few hours for a TDD base "
        "station); TS 38.133 itself was not read",
        url="https://www.ericsson.com/en/reports-and-papers/ericsson-technology-review/articles/5g-synchronization-requirements-and-solutions",  # noqa: E501
    ),
    SourceLink(
        label="ServNet UK, a reseller's copy of Dell's technical guide: "
        "optional Microchip PLL module with a 4- or 8-hour OCXO",
        url=RATING_URL,
    ),
]

SCENARIOS = [
    ScenarioInfo(
        id=BASELINE,
        name="Bring-up",
        summary=L(
            standard=(
                "The cell site from no DC to three sectors on air. The clock "
                "locks before any carrier."
            ),
            novice=(
                "The mast's server from the moment power arrives to the "
                "moment its three radios start transmitting. Its clock is set "
                "before any radio is allowed to talk."
            ),
            expert="DC to 3 sectors on air; lock before first carrier.",
        ),
    ),
    ScenarioInfo(
        id=TIMING_LOSS,
        name="Timing loss, with the holdover module",
        summary=L(
            standard=(
                "An hour after the sectors go on air, PTP is lost; two hours "
                "later SyncE goes too. The timing module's oven-controlled "
                "crystal holds the time error inside 1.5 us for about 13.7 "
                "hours, the source returns at ten, and the sectors never "
                "leave the air. Oscillator figures are estimates."
            ),
            novice=(
                "An hour after the mast goes live, it loses the network "
                "signal that sets its clock. Two hours later it loses the one "
                "that sets its clock's speed as well. A heated, very stable "
                "crystal in the optional timing module keeps the clock "
                "close enough to correct for nearly fourteen "
                "hours. The network comes back after ten, and the radios "
                "never stop. The crystal's figures are estimates."
            ),
            expert=(
                "PTP lost, SyncE kept 2 h, then both lost: OCXO holds "
                "|x| < 1.5 us ~13.7 h; source back at 10 h; carriers stay "
                "up. Oscillator figures estimated."
            ),
        ),
        oscillator=OCXO.name,
        sources=SOURCES,
    ),
    ScenarioInfo(
        id=TIMING_LOSS_TCXO,
        name="Timing loss, without the module",
        summary=L(
            standard=(
                "The same outage on a sled with a plain crystal. SyncE "
                "carries it through the first two hours exactly as before; "
                "once SyncE goes the crystal has about 20 minutes, and the "
                "sled mutes its carriers when the time error reaches 1.5 us. "
                "They return when the source does. Oscillator figures are "
                "estimates."
            ),
            novice=(
                "The same outage on a server without the timing module, "
                "running on an ordinary crystal. While the network still "
                "sets its clock's speed, nothing is different. Once that "
                "goes too, the ordinary crystal drifts so fast that after "
                "about twenty minutes the clock is too far off, and the "
                "server switches its radios off rather than talk over its "
                "neighbours. They come back only when the network does. The "
                "crystal's figures are estimates."
            ),
            expert=(
                "Same outage on a TCXO: SyncE hours identical; free-run "
                "holdover ~20 min, carriers muted at |x| = 1.5 us, back "
                "after relock. Oscillator figures estimated."
            ),
        ),
        oscillator=TCXO.name,
        sources=SOURCES,
    ),
]

SCENARIO_IDS = [s.id for s in SCENARIOS]


def _ns(x_s: float) -> float:
    return round(x_s * 1e9, 1)


def _left(budget_s: float, x_s: float, osc: Oscillator, synce_kept: bool) -> int:
    return int(floor(holdover_s(budget_s, x_s, osc, synce_kept=synce_kept)))


def _hm(seconds: float) -> str:
    if seconds >= 3_600:
        return f"{seconds / 3_600:.1f} h"
    return f"{seconds / 60:.1f} min"


def _outage(osc: Oscillator, start: CellSiteState) -> list[CellSiteState]:
    """Steps 9 onward: the outage on one oscillator."""
    everything = start.active_regions
    base = start.model_dump(
        exclude={
            "step", "phase", "label", "description", "elapsed_seconds",
            "cycle_cost", "frequency_locked", "timing_locked",
            "sectors_on_air", "unsynced_sectors", "time_error_ns",
            "holdover_left_s", "in_holdover", "oscillator", "active_regions",
            "power_watts", "fan_percent",
        }
    )
    sectors = start.sectors_on_air
    t_loss = start.elapsed_seconds + ON_AIR_BEFORE_LOSS_S
    t_synce_lost = t_loss + SYNCE_ONLY_S + SYNCE_LOSS_GAP_S
    module = osc is OCXO
    who = "the timing module's oven-controlled crystal" if module else "the plain crystal"

    def state(
        step: int,
        phase: str,
        label: str,
        description: str,
        elapsed: int,
        *,
        x_s: float,
        left_s: int,
        holdover: bool,
        frequency: bool,
        locked: bool,
        on_air: int,
        watts: int = 430,
        cycle_cost: int = 1,
    ) -> CellSiteState:
        within = holdover and x_s * 1e9 < BUDGET_NS
        return CellSiteState(
            **base,
            step=step,
            phase=phase,
            label=label,
            description=description,
            active_regions=everything,
            elapsed_seconds=elapsed,
            cycle_cost=cycle_cost,
            frequency_locked=frequency,
            timing_locked=locked,
            sectors_on_air=on_air,
            unsynced_sectors=unsynced_sectors(on_air, locked, within),
            power_watts=watts,
            fan_percent=65 if on_air else 60,
            time_error_ns=_ns(x_s),
            holdover_left_s=left_s,
            in_holdover=holdover,
            oscillator=osc.name,
        )

    # Step 9: PTP lost, SyncE kept.
    x9 = X0_S
    s9 = state(
        9, "ptp-lost", "PTP lost: SyncE still arrives",
        L(
            standard=(
                f"An hour after the sectors went on air the PTP messages "
                f"stop: the grandmaster or the path to it has failed. The "
                f"physical layer has not, so SyncE still arrives on the "
                f"transport ports and the sled keeps the network's "
                f"frequency. timingLocked turns false and the sled is in "
                f"holdover, starting from a time error of "
                f"{_ns(x9):.0f} ns (an estimate). With SyncE the residual "
                f"frequency offset is about 1e-12 and the oscillator's "
                f"aging no longer accumulates, so the error grows about "
                f"3.6 ns an hour: {_hm(_left(TDD_BUDGET_S, x9, osc, True))} "
                f"to the 1.5 us budget. The sectors stay on air, and "
                f"unsyncedSectors stays 0 because the error is inside the "
                f"budget. This is the same on any sled, module or not."
            ),
            novice=(
                f"An hour after the mast went live, the messages that tell "
                f"the server the time stop arriving. Something upstream has "
                f"failed. The other signal, the steady beat that sets the "
                f"clock's speed, still comes in on the same cables, so the "
                f"clock keeps ticking at exactly the right rate. It just "
                f"cannot be corrected any more. It starts {_ns(x9):.0f} "
                f"billionths of a second off (an estimate) and, ticking at "
                f"the right rate, drifts only about three and a half more "
                f"each hour. At that pace it would take about two weeks to "
                f"reach the limit of 1.5 millionths of a second. The radios "
                f"keep transmitting. Any server would do this well, with or "
                f"without the timing module."
            ),
            expert=(
                f"PTP lost, SyncE kept: y = 1e-12, a = 0. x0 = "
                f"{_ns(x9):.0f} ns (est.). Holdover "
                f"{_hm(_left(TDD_BUDGET_S, x9, osc, True))}. Sectors on air, "
                f"unsynced 0."
            ),
        ),
        t_loss, x_s=x9, left_s=_left(TDD_BUDGET_S, x9, osc, True),
        holdover=True, frequency=True, locked=False, on_air=sectors,
    )

    # Step 10: two hours on SyncE alone.
    x10 = time_error_s(SYNCE_ONLY_S, X0_S, osc, synce_kept=True)
    s10 = state(
        10, "ptp-lost", "Two hours on SyncE alone",
        L(
            standard=(
                f"Two hours later PTP is still down. The time error has "
                f"grown from {_ns(X0_S):.0f} to {_ns(x10):.1f} ns, about 7 ns "
                f"in two hours, because the frequency is still the "
                f"network's. This is the second lesson in numbers: "
                f"frequency is most of the battle. Keep it and the "
                f"oscillator's own quality hardly matters, which is why the "
                f"sled locks SyncE first and PTP second at bring-up. The "
                f"playback dwells here because two hours pass."
            ),
            novice=(
                f"Two hours pass with no time messages. The clock is now "
                f"{_ns(x10):.1f} billionths of a second off, only about 7 "
                f"more than when the messages stopped, because it still "
                f"ticks at the network's speed. Getting the speed right is "
                f"most of the job, which is why the server sets its speed "
                f"first and its time second when it starts up."
            ),
            expert=(
                f"+2 h on SyncE: x = {_ns(x10):.1f} ns. Frequency is most of "
                f"the battle; the oscillator barely matters yet."
            ),
        ),
        t_loss + SYNCE_ONLY_S, x_s=x10,
        left_s=_left(TDD_BUDGET_S, x10, osc, True),
        holdover=True, frequency=True, locked=False, on_air=sectors,
        cycle_cost=4,
    )

    # Step 11: SyncE lost too; the oscillator is alone.
    x11 = time_error_s(SYNCE_ONLY_S + SYNCE_LOSS_GAP_S, X0_S, osc, synce_kept=True)
    t_hold = holdover_s(TDD_BUDGET_S, x11, osc)
    s11 = state(
        11, "synce-lost", "SyncE lost too: the oscillator is alone",
        L(
            standard=(
                f"A minute later the transport links lose SyncE as well, "
                f"and frequencyLocked turns false. Now {who} is the only "
                f"clock. Its residual frequency offset (about "
                f"{osc.y0:.0e}) and its aging (about {osc.aging_per_day:.0e} "
                f"a day) both act, so the error grows as x0 + y t + a t^2/2 "
                f"from {_ns(x11):.1f} ns, and holdoverLeft falls from about "
                f"two weeks to {_hm(t_hold)}. Both oscillator figures are "
                f"estimates inside wide ranges; the scale (hours for an "
                f"oven-controlled crystal, minutes for a plain one) is the "
                f"lesson, and it survives an order of magnitude either way."
            ),
            novice=(
                f"A minute later the speed signal goes too. Now the server "
                f"has only its own crystal to keep time, here "
                f"{who}. The crystal ticks a tiny bit fast or slow, and the "
                f"error grows a little faster every hour as the crystal "
                f"ages. With this crystal the clock has about "
                f"{_hm(t_hold)} before it is 1.5 millionths of a second "
                f"off. The crystal's figures are estimates."
            ),
            expert=(
                f"SyncE lost: free-run on {osc.name.upper()}, y0 "
                f"{osc.y0:.0e}, a {osc.aging_per_day:.0e}/day (est.). x0 "
                f"{_ns(x11):.1f} ns; holdover {_hm(t_hold)}."
            ),
        ),
        t_loss + SYNCE_ONLY_S + SYNCE_LOSS_GAP_S, x_s=x11,
        left_s=int(floor(t_hold)),
        holdover=True, frequency=False, locked=False, on_air=sectors,
    )

    tcxo_hold = holdover_s(
        TDD_BUDGET_S,
        time_error_s(SYNCE_ONLY_S + SYNCE_LOSS_GAP_S, X0_S, TCXO, synce_kept=True),
        TCXO,
    )
    restore_at = t_synce_lost + FREE_RUN_UNTIL_RESTORE_S + RELOCK_S

    if module:
        t12 = round(tcxo_hold)
        x12 = time_error_s(t12, x11, osc)
        s12 = state(
            12, "synce-lost", "Twenty minutes: where a plain crystal would mute",
            L(
                standard=(
                    f"{_hm(t12)} after SyncE went, the moment a sled "
                    f"without the module would have muted (the "
                    f"timing-loss-tcxo scenario), this one's error is "
                    f"{_ns(x12):.1f} ns, barely moved. That is the first "
                    f"lesson: the oscillator is the holdover. The module "
                    f"turns a timing outage from 'sectors drop' into "
                    f"'sectors stay up through the night'."
                ),
                novice=(
                    f"About twenty minutes in. A server without the timing "
                    f"module would have switched its radios off by now. "
                    f"This one's clock is {_ns(x12):.1f} billionths of a "
                    f"second off, hardly different. The heated crystal is "
                    f"what keeps the mast on air."
                ),
                expert=(
                    f"+{_hm(t12)} free-run: x = {_ns(x12):.1f} ns; the TCXO "
                    f"sled mutes here. The oscillator is the holdover."
                ),
            ),
            t_synce_lost + t12, x_s=x12,
            left_s=int(floor((t_hold - t12))),
            holdover=True, frequency=False, locked=False, on_air=sectors,
        )
        x13 = time_error_s(OCXO_LATE_LOOK_S, x11, osc)
        s13 = state(
            13, "synce-lost", "Eight hours on the oven-controlled crystal",
            L(
                standard=(
                    f"Eight hours into free-run the error is "
                    f"{_ns(x13):.0f} ns and growing faster, because aging "
                    f"adds a quadratic term; {_hm((t_hold - OCXO_LATE_LOOK_S))} "
                    f"remain. A reseller's copy of Dell's guide rates the module's "
                    f"crystal for four or eight hours of holdover. Read "
                    f"backwards through this model with a 1.2 us margin, an "
                    f"8-hour rating means the residual offset after lock, "
                    f"temperature included, stays under about 3.3e-11; a "
                    f"4-hour rating, under about 7.9e-11. That is an "
                    f"inference from the model, not a Microchip or Dell "
                    f"figure. The sectors are still on air."
                ),
                novice=(
                    f"Eight hours with no network clock at all. The error is "
                    f"{_ns(x13):.0f} billionths of a second and growing a "
                    f"little faster each hour, with about "
                    f"{_hm((t_hold - OCXO_LATE_LOOK_S))} left. A "
                    f"reseller's copy of Dell's guide rates this crystal "
                    f"for four or eight hours; this twin's estimated crystal "
                    f"does a little better. The radios are still on."
                ),
                expert=(
                    f"+8 h free-run: x = {_ns(x13):.0f} ns, "
                    f"{_hm((t_hold - OCXO_LATE_LOOK_S))} left. 8 h "
                    f"rating implies y < ~3.3e-11; 4 h, < ~7.9e-11 "
                    f"(inference). On air."
                ),
            ),
            t_synce_lost + OCXO_LATE_LOOK_S, x_s=x13,
            left_s=int(floor((t_hold - OCXO_LATE_LOOK_S))),
            holdover=True, frequency=False, locked=False, on_air=sectors,
            cycle_cost=4,
        )
    else:
        t12 = round(t_hold / 2)
        x12 = time_error_s(t12, x11, osc)
        s12 = state(
            12, "synce-lost", "Ten minutes on a plain crystal",
            L(
                standard=(
                    f"Ten minutes after SyncE went, the plain crystal's "
                    f"error is {_ns(x12):.0f} ns: it drifts about a "
                    f"nanosecond every second. "
                    f"{_hm((t_hold - t12))} remain. The "
                    f"sectors are still on air and inside the budget."
                ),
                novice=(
                    f"Ten minutes on the ordinary crystal. The clock is "
                    f"already {_ns(x12):.0f} billionths of a second off and "
                    f"slipping about one more every second. The radios are "
                    f"still on, with about "
                    f"{_hm((t_hold - t12))} to go."
                ),
                expert=(
                    f"+{_hm(t12)} TCXO free-run: x = {_ns(x12):.0f} ns, "
                    f"~1 ns/s. On air."
                ),
            ),
            t_synce_lost + t12, x_s=x12,
            left_s=int(floor((t_hold - t12))),
            holdover=True, frequency=False, locked=False, on_air=sectors,
        )
        x13 = time_error_s(t_hold, x11, osc)
        s13 = state(
            13, "muted", "The error reaches the budget: carriers muted",
            L(
                standard=(
                    f"{_hm(t_hold)} after SyncE went, the time error reaches "
                    f"{_ns(x13):.0f} ns, the 1.5 us budget. The DU mutes all "
                    f"{sectors} carriers rather than transmit into its "
                    f"neighbours' receive slots, so sectorsOnAir drops to 0 "
                    f"and unsyncedSectors stays 0. That is the first lesson "
                    f"from the other side: without the module the holdover "
                    f"is minutes. The radios stay off until the source "
                    f"returns."
                ),
                novice=(
                    f"About twenty minutes after the speed signal went, the "
                    f"clock is 1.5 millionths of a second off, the limit. "
                    f"Rather than talk over the neighbouring masts, the "
                    f"server switches all {sectors} radios off. Phones "
                    f"nearby lose this mast and must find another. The "
                    f"radios stay off until the network clock comes back."
                ),
                expert=(
                    f"|x| = 1.5 us at +{_hm(t_hold)}: carriers muted, "
                    f"sectorsOnAir 0, unsynced 0. Minutes, not hours."
                ),
            ),
            t_synce_lost + round(t_hold), x_s=x13, left_s=0,
            holdover=True, frequency=False, locked=False, on_air=0,
            watts=380, cycle_cost=4,
        )

    # Step 14: the source returns and the clock relocks.
    s14 = state(
        14, "restored", "Source restored and relocked",
        L(
            standard=(
                f"Ten hours after SyncE went, the transport path recovers. "
                f"The sled locks SyncE, then PTP, as at bring-up, and after "
                f"about five minutes (illustrative) timingLocked is true "
                f"again and the error is back near {_ns(X0_S):.0f} ns. "
                + (
                    "On this sled the sectors never left the air."
                    if module
                    else "Only now do the carriers come back on air, after "
                    "nearly ten hours dark."
                )
                + f" holdoverLeft reads what a fresh loss would leave: "
                f"{_hm(holdover_s(TDD_BUDGET_S, X0_S, osc))} on this "
                f"oscillator with SyncE gone."
            ),
            novice=(
                "Ten hours later the network connection recovers. The server "
                "sets its clock's speed and then its time again, as it did "
                "at start-up, which takes a few minutes. "
                + (
                    "The radios were on the whole time."
                    if module
                    else "Only now do the radios come back on, after nearly "
                    "ten hours off."
                )
            ),
            expert=(
                "Source back at +10 h; SyncE then PTP relock, ~300 s "
                "(illustrative). "
                + ("Carriers never dropped." if module else "Carriers back after ~10 h dark.")
            ),
        ),
        restore_at, x_s=X0_S,
        left_s=int(floor(holdover_s(TDD_BUDGET_S, X0_S, osc))),
        holdover=False, frequency=True, locked=True, on_air=sectors,
        cycle_cost=3,
    )
    return [s9, s10, s11, s12, s13, s14]


def simulate_scenario(scenario: str = BASELINE) -> list[CellSiteState]:
    """The bring-up, or the bring-up followed by an outage. Raises KeyError
    for an unknown id."""
    if scenario == BASELINE:
        return simulate()
    osc = {TIMING_LOSS: OCXO, TIMING_LOSS_TCXO: TCXO}[scenario]
    bringup = simulate()
    return [*bringup, *_outage(osc, bringup[-1])]


__all__ = [
    "BASELINE",
    "BUDGET_NS",
    "BUDGET_SOURCE",
    "SCENARIOS",
    "SCENARIO_IDS",
    "SOURCES",
    "TIMING_LOSS",
    "TIMING_LOSS_TCXO",
    "simulate_scenario",
]
