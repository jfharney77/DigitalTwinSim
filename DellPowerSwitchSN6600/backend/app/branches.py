"""One restricted branch on the shared manifold (DCI-205). Pure: no FastAPI,
no IO, no timers.

The bring-up trace treats the eight switches as identical branches. This module
lets one of them differ. Each branch obeys the turbulent law dp = R q^2, all
of them see the same manifold dp, so q is proportional to 1/sqrt(R). ``k`` is
a branch's resistance divided by the normal one.

Two pump behaviours, both estimates, because neither NVIDIA's manual pages nor
any Dell material this twin read says which a CDU for this rack uses:

* ``constant-flow`` — the CDU holds the rack total; the others take up what
  the restricted branch loses, and the manifold dp rises.
* ``constant-pressure`` — the CDU holds the manifold dp; the others stay at
  their design flow, and the rack total falls.

NVIDIA's: 5.7 L/min and 3.3 kW per switch, 16.5 psi at that flow, 45 °C
maximum supply. The twin's: the quadratic law (a bound, not a prediction,
where the flow is nearly closed off), the two pump modes, the rise limits, an
ideal manifold with no pressure gradient, and the coolant values of
``engine`` (Dow's 30 % glycol table standing in for PG25).
"""

from __future__ import annotations

import math

from .anatomy import SWITCHES_PER_RACK
from .engine import (
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    SUPPLY_MAX_C,
    SWITCH_FLOW_LPM,
    SWITCH_TYPICAL_WATTS,
    coolant_rise_c,
    rack_flow_lpm,
)
from .leveling import L
from .models import (
    BranchCase,
    BranchesResponse,
    BranchPump,
    BranchTolerance,
)

CONSTANT_FLOW = "constant-flow"
CONSTANT_PRESSURE = "constant-pressure"
PUMPS = (CONSTANT_FLOW, CONSTANT_PRESSURE)

#: NVIDIA: pressure drop through one SN6600-LD at its stated flow.
SWITCH_DP_PSI = 16.5
#: Estimates: two rise limits a designer might state. Neither NVIDIA nor Dell
#: material read for this twin states a maximum return temperature or rise.
RISE_LIMITS_C = (12.0, 15.0)
#: The resistance factors the page offers.
K_CHOICES = (1.0, 2.0, 3.0, 4.0, 9.0, 25.0, 100.0)


def _check(k_values: list[float], pump: str) -> None:
    if pump not in PUMPS:
        raise ValueError(f"unknown pump behaviour {pump!r}")
    if not k_values or any(k <= 0 for k in k_values):
        raise ValueError("every branch needs a resistance factor above zero")


def branch_flows(k_values: list[float], pump: str = CONSTANT_FLOW,
                 total_lpm: float | None = None) -> list[float]:
    """L/min in each branch, unrounded. ``total_lpm`` is the healthy rack
    total: what a constant-flow CDU holds, and what sets the manifold dp a
    constant-pressure CDU holds."""
    _check(k_values, pump)
    total = rack_flow_lpm(len(k_values)) if total_lpm is None else total_lpm
    conductance = [1.0 / math.sqrt(k) for k in k_values]
    if pump == CONSTANT_FLOW:
        per_unit = total / sum(conductance)
    else:
        per_unit = total / len(k_values)
    return [per_unit * c for c in conductance]


def branch_rises(flows: list[float], watts: int = SWITCH_TYPICAL_WATTS) -> list[float]:
    """Each branch's coolant rise in °C, unrounded: one switch's heat into its
    own branch."""
    return [watts / (q / 60.0 * COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K)
            for q in flows]


def rack_readings(flows: list[float], watts: int = SWITCH_TYPICAL_WATTS) -> tuple[float, float]:
    """(total L/min, mixed return rise °C): what rack-level instruments read."""
    total = sum(flows)
    return (round(total, 1), coolant_rise_c(watts * len(flows), total))


def manifold_dp_ratio(k_values: list[float], flows: list[float]) -> float:
    """Manifold pressure difference over the healthy one (any branch gives the
    same answer, which is what "shared manifold" means)."""
    return k_values[0] * (flows[0] / SWITCH_FLOW_LPM) ** 2


def min_flow_lpm(rise_limit_c: float, watts: int = SWITCH_TYPICAL_WATTS) -> float:
    return watts * 60.0 / (rise_limit_c * COOLANT_DENSITY_KG_PER_L * COOLANT_CP_J_PER_KG_K)


def tolerated_k(rise_limit_c: float, pump: str = CONSTANT_FLOW,
                branches: int = SWITCHES_PER_RACK) -> float:
    """The resistance factor at which one restricted branch reaches the rise
    limit (closed form of :func:`branch_flows`)."""
    _check([1.0], pump)
    q = min_flow_lpm(rise_limit_c)
    if q > SWITCH_FLOW_LPM:
        raise ValueError(f"a healthy branch already exceeds a {rise_limit_c} °C rise")
    if pump == CONSTANT_PRESSURE:
        return (SWITCH_FLOW_LPM / q) ** 2
    total = rack_flow_lpm(branches)
    return ((total / q - 1.0) / (branches - 1)) ** 2


def case(k: float, pump: str, position: int = 0) -> BranchCase:
    """One branch at ``k``, the other seven normal."""
    ks = [1.0] * SWITCHES_PER_RACK
    ks[position] = k
    flows = branch_flows(ks, pump)
    rises = branch_rises(flows)
    other = (position + 1) % SWITCHES_PER_RACK
    total, mixed = rack_readings(flows)
    return BranchCase(
        k=k,
        starved_flow_lpm=round(flows[position], 2),
        other_flow_lpm=round(flows[other], 2),
        starved_rise_c=round(rises[position], 1),
        other_rise_c=round(rises[other], 1),
        rack_flow_lpm=total,
        mixed_rise_c=mixed,
        manifold_psi=round(SWITCH_DP_PSI * manifold_dp_ratio(ks, flows), 1),
        return_at_max_supply_c=round(SUPPLY_MAX_C + rises[position], 1),
    )


def _pump(pump: str, name: str, note: str) -> BranchPump:
    return BranchPump(id=pump, name=name, meter_note=note,
                      cases=[case(k, pump) for k in K_CHOICES])


def response() -> BranchesResponse:
    """Everything ``GET /api/branches`` serves."""
    healthy = case(1.0, CONSTANT_FLOW)
    return BranchesResponse(
        switches=SWITCHES_PER_RACK,
        healthy_flow_lpm=SWITCH_FLOW_LPM,
        healthy_rise_c=healthy.other_rise_c,
        design_flow_lpm=rack_flow_lpm(),
        switch_watts=SWITCH_TYPICAL_WATTS,
        intro=L(
            novice=(
                "The eight switches drink from one shared cold pipe. If the "
                "path through one of them is partly blocked, by a coupler "
                "that is not pushed fully home, a bent hose or dirt in the "
                "cooling plate, less liquid goes through that switch and it "
                "comes out warmer. Pick a switch, choose how blocked it is "
                "and how the pump behaves, and compare what that switch feels "
                "with what the instruments for the whole rack show."
            ),
            standard=(
                "Eight branches share one manifold. A coupler not fully "
                "seated, a kinked hose or a fouled cold plate raises the "
                "resistance of one of them, its flow falls and its coolant "
                "leaves hotter. Pick a switch, a resistance factor and a pump "
                "behaviour, then compare that branch with what the "
                "rack-level instruments read."
            ),
            expert="One branch at k x R on a shared manifold; q ~ 1/sqrt(k).",
        ),
        provenance=L(
            novice=(
                "Where the numbers come from. NVIDIA, the switch's maker, "
                "gives the liquid per switch (5.7 litres a minute), the "
                "power (3,300 watts), the pressure needed to push the liquid "
                "through (16.5 psi) and the warmest liquid allowed in "
                "(45 °C). This twin supplied the rest: how flow shrinks as a "
                "blockage grows, the two ways the pump might behave, the 12 "
                "and 15 degree limits, and the properties of the liquid. "
                "Treat those as estimates."
            ),
            standard=(
                "NVIDIA's figures: 5.7 L/min and 3.3 kW typical per switch, "
                "16.5 psi at that flow, 45 °C maximum supply. The twin's "
                "estimates: resistance that goes as flow squared, the two "
                "pump behaviours, the 12 and 15 °C rise limits, an ideal "
                "manifold, and Dow's 30% glycol table standing in for PG25. "
                "NVIDIA's liquid cooling page states no maximum return "
                "temperature or rise, and no Dell material saying whether "
                "its pumps hold flow or pressure was found."
            ),
            expert=(
                "NVIDIA: 5.7 lpm, 3.3 kW, 16.5 psi, 45 C max supply. Estimates: "
                "dp = R q^2, pump mode, rise limits, no manifold gradient, "
                "Dow PG30 for PG25."
            ),
        ),
        pumps=[
            _pump(CONSTANT_FLOW, "CDU holds flow", L(
                novice=(
                    "The pump keeps the total at 45.6 litres a minute, so the "
                    "other seven switches take what the blocked one loses. "
                    "The rack's flow meter and the temperature of the mixed "
                    "liquid going back do not change at all, however blocked "
                    "the one switch is. The pressure the pump has to supply "
                    "does rise, but it does not say which switch is in "
                    "trouble. A thermometer on each switch's own outlet does."
                ),
                standard=(
                    "The rack meter does not move: total flow stays 45.6 "
                    "L/min and the mixed return rise stays 8.7 °C at every "
                    "factor, because the same heat leaves in the same total "
                    "flow. The manifold pressure difference does rise, but it "
                    "does not name a branch. A temperature on each switch's "
                    "own outlet does."
                ),
                expert=(
                    "Total flow and mixed dT invariant in k. Manifold dp rises; "
                    "no branch is identified without per-branch temperature."
                ),
            )),
            _pump(CONSTANT_PRESSURE, "CDU holds pressure", L(
                novice=(
                    "The pump keeps the push the same, so the other seven "
                    "switches carry on as before and the rack simply takes in "
                    "a little less liquid. The rack's flow meter does drop, "
                    "but only by a few percent until the switch is badly "
                    "blocked, which is easy to shrug off as normal wobble. A "
                    "thermometer on each switch's own outlet finds it at once."
                ),
                standard=(
                    "The rack meter moves a little: the other seven stay at "
                    "5.7 L/min and the total loses only what the restricted "
                    "branch loses, about 4% of 45.6 at twice normal resistance "
                    "and 11% when it is nearly closed. The mixed return rise "
                    "creeps up by about a degree at most. Neither names a "
                    "branch. A temperature on each switch's own outlet does."
                ),
                expert=(
                    "Total falls by the one branch's deficit (single-digit % "
                    "up to k = 9); mixed dT up about 1 C; branch unidentified."
                ),
            )),
        ],
        tolerances=[
            BranchTolerance(
                rise_limit_c=limit,
                min_flow_lpm=round(min_flow_lpm(limit), 2),
                k_constant_flow=round(tolerated_k(limit, CONSTANT_FLOW), 2),
                k_constant_pressure=round(tolerated_k(limit, CONSTANT_PRESSURE), 2),
            )
            for limit in RISE_LIMITS_C
        ],
    )
