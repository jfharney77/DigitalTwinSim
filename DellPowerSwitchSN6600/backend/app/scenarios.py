"""The selectable traces: the healthy bring-up, and two opt-in failures
(DCI-205 and TI-062, the latter in ``flowloss``). Pure: no FastAPI, no IO, no timers.

``starved-branch`` is the healthy trace, step for step, plus one step after
``steady`` in which switch 5's branch has four times the normal resistance.
Only that step carries per-switch flow and rise."""

from __future__ import annotations

from .branches import CONSTANT_FLOW, branch_flows, branch_rises, rack_readings
from .engine import LOOP, SWITCHES, simulate
from .flowloss import FLOW_LOST, flow_lost
from .leveling import L
from .models import BranchState, RackState, Scenario

HEALTHY = "healthy"
STARVED = "starved-branch"
STARVED_SWITCH = 5  # 1-based
STARVED_K = 4.0


def starved_branch() -> list[RackState]:
    trace = simulate()
    last = trace[-1]
    ks = [1.0] * len(SWITCHES)
    ks[STARVED_SWITCH - 1] = STARVED_K
    flows = branch_flows(ks, CONSTANT_FLOW)
    total, mixed = rack_readings(flows)
    extra = BranchState(
        **{
            **last.model_dump(),
            "step": last.step + 1,
            "label": "Switch 5's branch is restricted, and the rack meter does not move",
            "description": L(
                novice=(
                    "Something now partly blocks the liquid's path through "
                    "switch 5: say a coupler that has not gone fully home. "
                    "The path is four times as hard to push through, so "
                    "switch 5 gets about 3 litres a minute instead of 5.7 and "
                    "its liquid comes out 16.4 degrees warmer instead of 8.7. "
                    "The pump in this example keeps the rack's total the "
                    "same, so the other seven get a little more. Now look at "
                    "the two readings for the whole rack: 45.6 litres a "
                    "minute and 8.7 degrees, exactly as before. Only a "
                    "reading on each switch shows which one is short of "
                    "liquid."
                ),
                plain=(
                    "Switch 5's branch now has four times the normal "
                    "resistance. With a CDU that holds flow (an assumption), "
                    "it gets 3.04 L/min and a 16.4 °C rise; the other seven "
                    "get 6.08 L/min and 8.2 °C. The rack still reads 45.6 "
                    "L/min and 8.7 °C mixed. The restriction is an example "
                    "the twin chose, not a measured fault."
                ),
                standard=(
                    "A partial restriction, four times normal resistance on "
                    "switch 5 (the twin's example), on a manifold whose CDU "
                    "is assumed to hold flow. Flow divides as the inverse "
                    "square root of resistance: switch 5 gets 3.04 L/min and "
                    "its coolant rises 16.4 °C, the other seven get 6.08 "
                    "L/min and rise 8.2 °C. The rack's total is still 45.6 "
                    "L/min and its mixed return still 8.7 °C. The bring-up "
                    "checked the loop once, at fill; this is what that check "
                    "cannot see later. What the switch does at this rise is "
                    "not in the sources read, and the links are shown as up."
                ),
                technical=(
                    "k = 4 on branch 5, constant-flow CDU (assumed): q5 = "
                    "45.6 / (7 + 0.5) x 0.5 = 3.04 L/min, dT 16.4 C; others "
                    "6.08 L/min, 8.2 C. Total 45.6, mixed dT 8.7 C. Manifold "
                    "dp up 14%. ASIC response not modelled."
                ),
                expert="k5 = 4: 3.04 lpm / 16.4 C. Rack 45.6 lpm, 8.7 C, unchanged.",
            ),
            "active_regions": [f"sw-{STARVED_SWITCH}", *[r for r in LOOP if r not in SWITCHES]],
            "flow_lpm": total,
            "coolant_rise_c": mixed,
            "elapsed_seconds": last.elapsed_seconds + 3_600,
            "cycle_cost": 3,
        },
        branch_flow_lpm=[round(q, 2) for q in flows],
        branch_rise_c=[round(r, 1) for r in branch_rises(flows)],
    )
    return [*trace, extra]


TRACES = {HEALTHY: simulate, STARVED: starved_branch, FLOW_LOST: flow_lost}

SCENARIOS = [
    Scenario(
        id=HEALTHY,
        name="Healthy bring-up",
        summary="The rack goes from dry to line rate with eight identical branches.",
    ),
    Scenario(
        id=STARVED,
        name="One starved switch",
        summary=L(
            novice=(
                "The same start-up, then one more step: the liquid's path "
                "through switch 5 is partly blocked, and the readings for "
                "the whole rack do not change."
            ),
            standard=(
                "The same bring-up, then one more step: switch 5's branch "
                "takes four times the normal resistance and the rack's flow "
                "and return readings stay where they were."
            ),
            expert="Bring-up plus k5 = 4 under constant flow.",
        ),
    ),
    Scenario(
        id=FLOW_LOST,
        name="Pumps stop",
        summary=L(
            novice=(
                "The same start-up, then the pumps stop. With no fans, a "
                "switch has only seconds before it must shut down, and it "
                "starts again only after the liquid is proven to be moving."
            ),
            standard=(
                "The same bring-up, then both pumps stop at full load: the "
                "standing coolant warms, the ASIC is shut down within "
                "seconds, and the restart waits for verified flow."
            ),
            expert="Bring-up, pump stop, ASIC trip, verified-flow restart.",
        ),
    ),
]
