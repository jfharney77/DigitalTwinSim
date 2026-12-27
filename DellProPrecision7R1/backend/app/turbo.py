"""The rack workstation's processor over its first minutes (DCI-173). Pure.

Additive: the session trace (``engine.py``) is unchanged and still places the
Core Ultra 9 285K at its 125 W rating during the long job. This runs the
shared model in ``twinkit/turbo.py`` for the 1U chassis, with the rack's inlet
air as the air at the cooler.
"""

from __future__ import annotations

from twinkit.turbo import (
    BoxThermal,
    TurboParameter,
    TurboParams,
    TurboResponse,
    average_after_gap,
    cooler_resistance,
    run_profile,
    turbo_seconds,
)

from .engine import PSU_WATTS, simulate
from .leveling import L

PL1_W = 125.0
PL2_W = 250.0
TAU_S = 56.0
COOLER_W = 125.0
HEATSINK_J_PER_K = 450.0
#: Dell states operation up to 35 degrees C; 35 is the default inlet.
INLET_C = 35.0
INLETS = (22.0, 27.0, 35.0)
PAUSE_S = 30.0
SECONDS = 300


def turbo_response(inlet_c: float = INLET_C) -> TurboResponse:
    params = TurboParams(pl1_w=PL1_W, pl2_w=PL2_W, tau_s=TAU_S)
    box = BoxThermal(
        r_ha_k_per_w=cooler_resistance(COOLER_W), c_h_j_per_k=HEATSINK_J_PER_K, inlet_c=inlet_c
    )
    parameters = [
        TurboParameter(name="PL1", value=PL1_W, unit="W",
                       source="Intel datasheet: recommended equal to base power. Dell's BIOS default is not published"),
        TurboParameter(name="PL2", value=PL2_W, unit="W", source="Intel: maximum turbo power of the 285K"),
        TurboParameter(name="tau", value=TAU_S, unit="s", source="estimate"),
        TurboParameter(name="idle package power", value=params.idle_w, unit="W", source="estimate"),
        TurboParameter(name="cooler class", value=COOLER_W, unit="W", source="estimate: a 1U cooler for a 125 W part"),
        TurboParameter(name="junction to heatsink", value=box.r_jc_k_per_w, unit="K/W", source="estimate"),
        TurboParameter(name="heatsink to air", value=round(box.r_ha_k_per_w, 3), unit="K/W",
                       source="derived from the cooler class (a modelling choice)"),
        TurboParameter(name="heatsink heat capacity", value=HEATSINK_J_PER_K, unit="J/K", source="estimate"),
        TurboParameter(name="air at the cooler", value=inlet_c, unit="°C",
                       source="rack inlet; Dell states operation up to 35 °C"),
        TurboParameter(name="junction limit", value=box.tj_max_c, unit="°C", source="Intel ARK"),
    ]
    first = turbo_seconds(params, PL2_W)
    again = turbo_seconds(params, PL2_W, average_after_gap(params, PAUSE_S))
    peak = max(s.rack_watts for s in simulate())
    with_turbo = peak + (PL2_W - PL1_W)
    loop = [(60.0, None), (60.0 + PAUSE_S, params.idle_w), (float(SECONDS), None)]
    return TurboResponse(
        mode="budget",
        modes=["budget"],
        title=L(standard="What the processor does before it reaches 125 W",
                novice="The processor's short sprint at the start of a job"),
        intro=L(
            standard=(
                f"The session above places the processor at 125 W. An all-core load from idle starts higher: "
                f"250 W for {first:.1f} s, then the running average reaches PL1."
            ),
            novice=(
                f"The session on this page shows the processor using 125 watts. When a heavy job starts "
                f"after a quiet spell, it can use twice that for about {first:.0f} seconds first."
            ),
            expert=f"285K, PL1 125 / PL2 250, tau {TAU_S:.0f} s: budget binds at {first:.1f} s from idle.",
        ),
        profiles=[
            run_profile(
                id="long-job",
                label="One long job",
                note=L(
                    standard="The budget ends the turbo long before the 1U heatsink is warm; the chip then "
                    "holds 125 W.",
                    novice="The time limit ends the sprint well before the cooler has warmed up.",
                ),
                params=params, box=box, parameters=parameters, duration_s=SECONDS,
            ),
            run_profile(
                id="build-and-test",
                label=f"A {PAUSE_S:.0f} s pause between jobs",
                note=L(
                    standard=(
                        f"A {PAUSE_S:.0f} s pause restores only part of the budget: the next burst lasts "
                        f"{again:.1f} s, against {first:.1f} s from idle."
                    ),
                    novice=(
                        f"After a {PAUSE_S:.0f} second rest the processor can only sprint for about "
                        f"{again:.0f} seconds, not {first:.0f}. The rest was too short."
                    ),
                ),
                params=params, box=box, parameters=parameters, duration_s=180, demand=loop,
            ),
        ],
        notes=[
            L(
                standard=(
                    f"Added to the trace's busiest step, the extra 125 W would make {with_turbo:.0f} W, still "
                    f"inside one {PSU_WATTS:.0f} W supply. An estimate: Dell publishes neither this machine's "
                    "power limits nor its cooler's rating."
                ),
                novice=(
                    f"Even with the sprint added, the machine would draw about {with_turbo:.0f} watts, within "
                    f"what one {PSU_WATTS:.0f} watt power supply gives. Much of this is informed guesswork."
                ),
            )
        ],
    )
