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

from .engine import CPUS, FITTED_CPU, RAIL_AMPS, VR_EFFICIENCY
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


def rail_of(setting: str) -> Rail:
    return Rail(amps=RAIL_AMPS * (2 if setting == "two-rail" else 1), efficiency=VR_EFFICIENCY)


def _parameters(cooler: str, setting: str) -> list[TurboParameter]:
    thermal = box(cooler)
    return [
        TurboParameter(name="PL1", value=PL1_W, unit="W",
                       source="Intel datasheet: recommended equal to base power. Dell's BIOS default is not published"),
        TurboParameter(name="PL2", value=PL2_W, unit="W", source="Intel: maximum turbo power of the 285K"),
        TurboParameter(name="tau", value=TAU_S, unit="s", source="estimate"),
        TurboParameter(name="idle package power", value=PARAMS.idle_w, unit="W", source="estimate"),
        TurboParameter(name="rail current", value=rail_of(setting).amps, unit="A",
                       source="Dell owner's manual: 18 A per rail. Which rails feed the processor is not published"),
        TurboParameter(name="regulator efficiency", value=VR_EFFICIENCY, unit="", source="estimate"),
        TurboParameter(name="cooler", value=float(cooler), unit="W", source="Dell's name for the cooler, read as its capacity"),
        TurboParameter(name="junction to heatsink", value=thermal.r_jc_k_per_w, unit="K/W", source="estimate"),
        TurboParameter(name="heatsink to air", value=round(thermal.r_ha_k_per_w, 3), unit="K/W",
                       source="derived from the cooler's name (a modelling choice)"),
        TurboParameter(name="heatsink heat capacity", value=thermal.c_h_j_per_k, unit="J/K", source="estimate"),
        TurboParameter(name="air at the cooler", value=INLET_C, unit="°C", source="estimate"),
        TurboParameter(name="junction limit", value=thermal.tj_max_c, unit="°C", source="Intel ARK"),
    ]


def handover_seconds() -> float:
    """When the 65 W cooler's heatsink takes over from the budget."""
    samples = simulate_turbo(PARAMS, box("65"), None, 0.05, duration_s=200)
    return next(s.seconds for s in samples if s.binding == "thermal")


def turbo_response() -> TurboResponse:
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
