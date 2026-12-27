"""The Slim's processor over its first five minutes (DCI-173 on DCI-172).

The shared model in ``twinkit/turbo.py`` with this chassis's two coolers and
two possible rail feeds. The power trace changes the processor's watts in one
step; this is the curve between those two numbers. Pure.
"""

from __future__ import annotations

from twinkit.turbo import (
    BoxThermal,
    Rail,
    TurboParameter,
    TurboParams,
    TurboResponse,
    cooler_resistance,
    run_profile,
    simulate_turbo,
)

from .engine import (
    CPU_RAIL,
    CPUS,
    FITTED_CPU,
    FITTED_GPU,
    FITTED_SUPPLY,
    GPUS,
    REST_W,
    VR_EFFICIENCY,
    psu_of,
    rail_cap_amps,
    total_cap_w,
)
from .leveling import L

PL1_W = float(CPUS[FITTED_CPU].base_w)
PL2_W = float(CPUS[FITTED_CPU].turbo_w)
TAU_S = 56.0
INLET_C = 35.0
SECONDS = 300
#: Heatsink heat capacity in J/K, per cooler. Estimates.
HEATSINK = {"65": 360.0, "125": 550.0}

PARAMS = TurboParams(pl1_w=PL1_W, pl2_w=PL2_W, tau_s=TAU_S)


def box(cooler: str) -> BoxThermal:
    return BoxThermal(
        r_ha_k_per_w=cooler_resistance(float(cooler)), c_h_j_per_k=HEATSINK[cooler], inlet_c=INLET_C
    )


def rail_of(setting: str, supply: str = FITTED_SUPPLY) -> Rail:
    return Rail(amps=rail_cap_amps(setting, supply), efficiency=VR_EFFICIENCY)


def supply_cap_w(supply: str) -> float | None:
    """What the small unit leaves the processor with the card at full draw. The
    360 W chart is of the processor alone, card idle, and takes no such cap."""
    if supply == FITTED_SUPPLY:
        return None
    return total_cap_w(GPUS[FITTED_GPU].board_w, REST_W, supply)


def _parameters(cooler: str, setting: str, supply: str = FITTED_SUPPLY) -> list[TurboParameter]:
    thermal = box(cooler)
    cap = supply_cap_w(supply)
    extra = [] if cap is None else [TurboParameter(
        name="left by the supply", value=cap, unit="W",
        source=f"{psu_of(supply).rating_w} W rating less the {GPUS[FITTED_GPU].board_w} W card and {REST_W} W "
               "(estimate) for the rest. The firmware's actual cap is not published",
    )]
    rails = (
        "Dell owner's manual: 18 A per rail." if cap is None
        else "Dell owner's manual, 260 W unit: 18 A and 16 A."
    )
    return extra + [
        TurboParameter(name="PL1", value=PL1_W, unit="W",
                       source="Intel datasheet: recommended equal to base power. Dell's BIOS default is not published"),
        TurboParameter(name="PL2", value=PL2_W, unit="W", source="Intel: maximum turbo power of the 285K"),
        TurboParameter(name="tau", value=TAU_S, unit="s", source="estimate"),
        TurboParameter(name="idle package power", value=PARAMS.idle_w, unit="W", source="estimate"),
        TurboParameter(name="rail current", value=rail_of(setting, supply).amps, unit="A",
                       source=f"{rails} Which rails feed the processor is not published"),
        TurboParameter(name="regulator efficiency", value=VR_EFFICIENCY, unit="", source="estimate"),
        TurboParameter(name="cooler", value=float(cooler), unit="W", source="Dell's name for the cooler, read as its capacity"),
        TurboParameter(name="junction to heatsink", value=thermal.r_jc_k_per_w, unit="K/W", source="estimate"),
        TurboParameter(name="heatsink to air", value=round(thermal.r_ha_k_per_w, 3), unit="K/W",
                       source="derived from the cooler's name (a modelling choice)"),
        TurboParameter(name="heatsink heat capacity", value=thermal.c_h_j_per_k, unit="J/K", source="estimate"),
        TurboParameter(name="air at the cooler", value=INLET_C, unit="°C", source="estimate"),
        TurboParameter(name="junction limit", value=thermal.tj_max_c, unit="°C", source="Intel ARK"),
    ]


def handover_seconds(supply: str = FITTED_SUPPLY) -> float:
    """When the 65 W cooler's heatsink takes over from the budget, or on the
    small unit from the supply's total."""
    samples = simulate_turbo(PARAMS, box("65"), None, 0.05, duration_s=SECONDS,
                             supply_w=supply_cap_w(supply))
    return next(s.seconds for s in samples if s.binding == "thermal")


def turbo_response(supply: str = FITTED_SUPPLY) -> TurboResponse:
    if supply != FITTED_SUPPLY:
        return _small_response(supply)
    over = round(handover_seconds())
    notes = {
        "125": L(
            standard="The budget ends the burst before the heatsink is warm; after that the watts are the "
            "125 W the trace shows.",
            novice="A time limit ends the processor's sprint before the cooler has warmed up. After that it "
            "runs at 125 watts for as long as needed.",
        ),
        "65": L(
            standard=(
                f"Two handovers. The budget ends the burst, then at {over} s the warm heatsink takes over and "
                "the watts sink from 125 towards 65 over the next couple of minutes."
            ),
            novice=(
                f"The sprint ends first. Then, about {over} seconds in, the small cooler has warmed up and "
                "the processor slows again, sliding down towards 65 watts over the following minutes."
            ),
        ),
    }
    profiles = []
    for setting in ("one-rail", "two-rail"):
        for cooler in ("125", "65"):
            profiles.append(run_profile(
                id=f"cooler-{cooler}-{setting}",
                label=f"{cooler} W cooler, {'one rail' if setting == 'one-rail' else 'two rails'}",
                note=notes[cooler],
                params=PARAMS,
                box=box(cooler),
                rail=rail_of(setting),
                parameters=_parameters(cooler, setting),
                duration_s=SECONDS,
            ))
    return TurboResponse(
        mode="budget",
        modes=["budget"],
        title=L(standard="From the burst to the watts that last", novice="How the processor slows as a job goes on"),
        intro=L(
            standard=(
                "Five minutes of all-core load from idle on the Core Ultra 9 285K, with the card idle, and "
                "the limiter that sets the watts named at each instant."
            ),
            novice=(
                "The first five minutes of a heavy job on the processor alone. The colour of the line says "
                "what is holding the processor back at that moment."
            ),
        ),
        profiles=profiles,
        notes=[
            L(
                standard=(
                    "Estimates throughout: Dell publishes neither this machine's power limits, its coolers' "
                    "ratings in watts of heat, nor which rails feed the processor."
                ),
                novice="Much of what is behind this chart is informed guesswork, and each guess is listed below.",
            )
        ],
    )


def _small_response(supply: str) -> TurboResponse:
    cap = supply_cap_w(supply)
    assert cap is not None
    rating = psu_of(supply).rating_w
    over = round(handover_seconds(supply))
    notes = {
        "125": L(
            standard=f"A flat line: the supply leaves {cap:g} W from the first instant, and the 125 W cooler "
            "never has a reason to take more away. The turbo burst is what the smaller unit removes.",
            novice=f"A flat line at {cap:g} watts. There is no sprint at the start, because the supply has "
            "nothing spare to sprint with.",
        ),
        "65": L(
            standard=f"{cap:g} W from the start, then at {over} s the warm heatsink takes over and the watts "
            "sink towards 65.",
            novice=f"The processor starts at {cap:g} watts, and about {over} seconds in the small cooler has "
            "warmed up and pulls it lower, towards 65 watts.",
        ),
    }
    profiles = [
        run_profile(
            id=f"cooler-{cooler}-{setting}",
            label=f"{cooler} W cooler, {'one rail' if setting == CPU_RAIL else 'two rails'}",
            note=notes[cooler],
            params=PARAMS,
            box=box(cooler),
            rail=rail_of(setting, supply),
            parameters=_parameters(cooler, setting, supply),
            duration_s=SECONDS,
            supply_w=cap,
        )
        for setting in ("one-rail", "two-rail")
        for cooler in ("125", "65")
    ]
    return TurboResponse(
        mode="budget",
        modes=["budget"],
        title=L(standard=f"The {rating} W unit takes the burst away", novice="With the smaller supply there is no sprint"),
        intro=L(
            standard=(
                f"Five minutes of all-core load from idle on the Core Ultra 9 285K with the card at full draw, "
                f"the case in which the {rating} W total leaves the processor {cap:g} W."
            ),
            novice=(
                "The first five minutes of a heavy job while the graphics card is also working flat out. The "
                "colour of the line says what is holding the processor back."
            ),
        ),
        profiles=profiles,
        notes=[
            L(
                standard=f"The {rating} W unit is not on the US configurator. The {cap:g} W ceiling is the "
                "rating less the card and an estimate for the rest; Dell publishes no firmware limit for it.",
                novice="This supply was not on the US configurator, and the limit drawn here is our own "
                "arithmetic. Dell does not say what the machine actually does.",
            )
        ],
    )
