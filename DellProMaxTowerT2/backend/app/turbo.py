"""The Tower T2's processor over its first two minutes (DCI-173).

Additive: the power trace (``engine.py``) is unchanged and still holds the
Core Ultra 9 285K at 250 W, which is ``mode=fixed`` here. ``mode=budget`` runs
the shared model in ``twinkit/turbo.py`` on this tower: once with Dell's
stated unlimited turbo (PL1 = PL2 = 250 W) and once with Intel's recommended
PL1 of 125 W. Pure.
"""

from __future__ import annotations

from twinkit.turbo import (
    BoxThermal,
    TurboParameter,
    TurboParams,
    TurboProfile,
    TurboResponse,
    TurboSample,
    cooler_resistance,
    run_profile,
    turbo_seconds,
)

from .engine import CPU_PEAK_W, CPUS, FITTED_CPU
from .leveling import L

MODES = ("fixed", "budget")
SECONDS = 120

PL1_W = float(CPUS[FITTED_CPU].base_w)
PL2_W = float(CPUS[FITTED_CPU].turbo_w)
TAU_S = 56.0
COOLER_W = 250.0
HEATSINK_J_PER_K = 1200.0
INLET_C = 35.0

_COOLER = BoxThermal(
    r_ha_k_per_w=cooler_resistance(COOLER_W), c_h_j_per_k=HEATSINK_J_PER_K, inlet_c=INLET_C
)

_DELL = TurboParams(pl1_w=PL2_W, pl2_w=PL2_W, tau_s=TAU_S)
_INTEL = TurboParams(pl1_w=PL1_W, pl2_w=PL2_W, tau_s=TAU_S)


def _parameters(pl1_source: str) -> list[TurboParameter]:
    return [
        TurboParameter(name="PL1", value=0, unit="W", source=pl1_source),
        TurboParameter(name="PL2", value=PL2_W, unit="W", source="Intel: maximum turbo power of the 285K"),
        TurboParameter(name="tau", value=TAU_S, unit="s", source="estimate"),
        TurboParameter(name="idle package power", value=10, unit="W", source="estimate"),
        TurboParameter(name="cooler class", value=COOLER_W, unit="W",
                       source="estimate: sized to carry Dell's stated 250 W; Dell publishes no rating"),
        TurboParameter(name="junction to heatsink", value=_COOLER.r_jc_k_per_w, unit="K/W", source="estimate"),
        TurboParameter(name="heatsink to air", value=round(_COOLER.r_ha_k_per_w, 3), unit="K/W",
                       source="derived from the cooler class (a modelling choice)"),
        TurboParameter(name="heatsink heat capacity", value=HEATSINK_J_PER_K, unit="J/K", source="estimate"),
        TurboParameter(name="air at the cooler", value=INLET_C, unit="°C", source="estimate"),
        TurboParameter(name="junction limit", value=_COOLER.tj_max_c, unit="°C", source="Intel ARK"),
    ]


def _with_pl1(pl1: float, source: str) -> list[TurboParameter]:
    rows = _parameters(source)
    rows[0] = TurboParameter(name="PL1", value=pl1, unit="W", source=source)
    return rows


def _fixed_profile() -> TurboProfile:
    flat = [
        TurboSample(seconds=float(t), power_w=float(CPU_PEAK_W), average_w=float(CPU_PEAK_W),
                    heatsink_c=0.0, junction_c=0.0, binding="turbo")
        for t in range(0, SECONDS + 1, 2)
    ]
    return TurboProfile(
        id="as-traced",
        label="As the power trace draws it",
        note=L(
            standard="One number with no time in it: the figure the budget ledger uses on every loaded step. "
            "No temperature is computed in this mode.",
            novice="The power story on this page uses one figure for the processor, 250 watts, whenever it "
            "is busy. It has no sense of time and no temperature, so the temperature line stays at zero here.",
            expert="Constant MTP. No thermal state; junction reads 0.",
        ),
        pl1_w=PL2_W,
        pl2_w=PL2_W,
        sustained_w=float(CPU_PEAK_W),
        changes=flat[:1],
        samples=flat,
        parameters=_with_pl1(PL2_W, "Dell's statement of 250 W with unlimited turbo duration"),
    )


def _budget_profiles() -> list[TurboProfile]:
    ends = round(turbo_seconds(_INTEL, PL2_W), 1)
    return [
        run_profile(
            id="dell-unlimited",
            label="PL1 250 W, as Dell states",
            note=L(
                standard="With PL1 raised to PL2 there is no budget to run out. The heatsink settles near the "
                "junction limit and the processor holds 250 W.",
                novice="Dell lets this tower keep the processor at 250 watts for as long as there is work. "
                "The cooler warms up slowly and levels off just under the chip's temperature limit.",
                expert="PL1 = PL2: binding stays turbo; Tj approaches about 104 °C.",
            ),
            params=_DELL,
            box=_COOLER,
            parameters=_with_pl1(PL2_W, "Dell's statement of 250 W with unlimited turbo duration"),
            duration_s=SECONDS,
        ),
        run_profile(
            id="intel-pl1",
            label="PL1 125 W, what-if",
            note=L(
                standard=f"With PL1 at Intel's recommended 125 W the same tower holds 250 W for {ends} s, "
                "then the running average reaches PL1 and the package drops to 125 W on a cool heatsink.",
                novice=f"If the processor were held to its everyday rating instead, it would run at 250 "
                f"watts for about {ends} seconds and then fall to 125, with plenty of cooling to spare.",
                expert=f"PL1 125 / PL2 250, tau {TAU_S:.0f} s: budget binds at {ends} s from idle.",
            ),
            params=_INTEL,
            box=_COOLER,
            parameters=_with_pl1(PL1_W, "Intel datasheet: PL1 recommended equal to base power"),
            duration_s=SECONDS,
        ),
    ]


def turbo_response(mode: str = "fixed") -> TurboResponse:
    return TurboResponse(
        mode=mode,
        modes=list(MODES),
        title=L(standard="How long the processor's 250 W lasts", novice="How long the processor can sprint"),
        intro=L(
            standard="The first two minutes of an all-core load from idle on the Core Ultra 9 285K, with the "
            "limiter that sets the watts named at each instant.",
            novice="A processor can run far above its everyday power for a while. This chart follows the "
            "first two minutes of a heavy job and says what is holding the processor back at each moment.",
            expert="285K all-core from idle, 0 to 120 s, binding limiter per sample.",
        ),
        profiles=[_fixed_profile()] if mode == "fixed" else _budget_profiles(),
        notes=[
            L(
                standard="An estimate: tau, the heatsink and the air temperature are not published for this "
                "machine. The power trace above does not change with this panel.",
                novice="Several of the numbers behind this chart are informed guesses, not published figures. "
                "The main power story on this page stays the same whichever view is picked here.",
            )
        ],
    )
