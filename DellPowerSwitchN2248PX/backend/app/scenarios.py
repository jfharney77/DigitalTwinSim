"""The other runs of the closet, as scenarios of ``/api/outlet``. Pure.

The default trace reserves by class and moves the closet to 240 V. Each
scenario is the same engine run with a different ``Run`` from
``app.engine.RUNS``; none of them changes the default trace. The numbers in
each ``ScenarioInfo`` are read off the scenario's own run.
"""

from __future__ import annotations

from .budget import AP_ASK_W, CAMERA_ASK_W, budget_w
from .engine import DEFAULT_RUN, RUN_BY_ID, simulate
from .leveling import L
from .models import ScenarioInfo

LLDP = "lldp-negotiated"
LOW_LINE = "stays-on-120v"
SCENARIOS = (LLDP, LOW_LINE)
assert DEFAULT_RUN.id not in SCENARIOS and all(s in RUN_BY_ID for s in SCENARIOS)


def _at(run_id: str, phase: str):
    return next(s for s in simulate(run_id) if s.phase == phase)


_D_PLUG, _D_LOST = _at(DEFAULT_RUN.id, "plug"), _at(DEFAULT_RUN.id, "supply-lost")
_L_PLUG, _L_LOST = _at(LLDP, "plug"), _at(LLDP, "supply-lost")
_S_FILL, _S_LOST = _at(LOW_LINE, "fill"), _at(LOW_LINE, "supply-lost")
_ONE_LOW, _TWO_LOW, _ONE_HIGH = budget_w(1, "low"), budget_w(2, "low"), budget_w(1, "high")

TITLES = {
    LLDP: "Reserve what each device asks for (LLDP)",
    LOW_LINE: "The closet stays on 120 V",
}

SUMMARIES = {
    LLDP: L(
        novice=(
            "The same closet, with one setting changed. The switch no "
            "longer sets aside a round 30 or 60 watts for each device. It "
            f"sets aside what the device asked for: {CAMERA_ASK_W:g} watts "
            f"for a camera and {AP_ASK_W:g} for an access point, which are "
            f"this project's estimates. On one supply at 120 volts, "
            f"{_L_PLUG.ports_powered} devices power where "
            f"{_D_PLUG.ports_powered} did. When a supply is pulled, "
            f"{_L_LOST.ports_shed} sockets go dark where "
            f"{_D_LOST.ports_shed} did."
        ),
        plain=(
            f"Ports reserve what devices ask for over LLDP ({CAMERA_ASK_W:g} "
            f"W and {AP_ASK_W:g} W, estimates). One 120-volt supply powers "
            f"{_L_PLUG.ports_powered} of 32 devices, not "
            f"{_D_PLUG.ports_powered}, and losing a supply turns off "
            f"{_L_LOST.ports_shed} ports, not {_D_LOST.ports_shed}."
        ),
        standard=(
            f"The same closet with LLDP-negotiated reservation: "
            f"{CAMERA_ASK_W:g} W a camera and {AP_ASK_W:g} W an access "
            f"point (estimates of this project). On {_ONE_LOW} W, "
            f"{_L_PLUG.aps_powered} access points and "
            f"{_L_PLUG.cameras_powered} cameras power where class-based "
            f"reservation powered {_D_PLUG.ports_powered} ports. At the "
            f"supply loss {_L_LOST.ports_shed} ports are shed to fit "
            f"{_ONE_HIGH:,} W, not {_D_LOST.ports_shed}."
        ),
        technical=(
            f"LLDP reservation ({CAMERA_ASK_W:g} W / {AP_ASK_W:g} W, est.): "
            f"{_L_PLUG.ports_powered}/32 on {_ONE_LOW} W vs "
            f"{_D_PLUG.ports_powered}/32 by class; PSU loss sheds "
            f"{_L_LOST.ports_shed} ports vs {_D_LOST.ports_shed}."
        ),
        expert=(
            f"LLDP: {_L_PLUG.ports_powered}/32 on {_ONE_LOW} W; PSU loss "
            f"sheds {_L_LOST.ports_shed}."
        ),
    ),
    LOW_LINE: L(
        novice=(
            "The same closet, but no electrician comes and the outlet stays "
            f"at 120 volts. With two supplies the switch has {_TWO_LOW:,} "
            "watts. When the wing fills all 48 sockets, that is "
            f"{_S_FILL.shortfall_w:,.0f} watts short. The ten new access "
            "points are set as more important than cameras, so plugging "
            f"them in turns off {_S_FILL.ports_shed} cameras that had been "
            f"working. When a supply is then pulled, only "
            f"{_S_LOST.ports_powered} devices stay on."
        ),
        plain=(
            f"The circuit is never moved to 240 volts. Two supplies give "
            f"{_TWO_LOW:,} W, which is {_S_FILL.shortfall_w:,.0f} W short "
            f"of a full switch: {_S_FILL.ports_powered} ports power and "
            f"{_S_FILL.ports_shed} cameras are displaced by new access "
            f"points. Losing a supply leaves {_S_LOST.ports_powered} ports."
        ),
        standard=(
            f"The closet stays on the low line. With two supplies the "
            f"budget is {_TWO_LOW:,} W against {_S_FILL.poe_demand_w:,.0f} "
            f"W for 48 loaded ports, {_S_FILL.shortfall_w:,.0f} W short: "
            f"{_S_FILL.aps_powered} access points and "
            f"{_S_FILL.cameras_powered} camera power, and "
            f"{_S_FILL.ports_shed} cameras that held power are displaced "
            f"by higher-priority ports. Pulling a supply leaves "
            f"{_ONE_LOW} W and {_S_LOST.ports_powered} ports."
        ),
        technical=(
            f"Low line throughout: {_TWO_LOW:,} W vs "
            f"{_S_FILL.poe_demand_w:,.0f} W, {_S_FILL.ports_powered}/48 up, "
            f"{_S_FILL.ports_shed} cameras preempted. PSU loss: {_ONE_LOW} "
            f"W, {_S_LOST.ports_powered}/48."
        ),
        expert=(
            f"Low line: {_S_FILL.ports_powered}/48 at {_TWO_LOW:,} W, "
            f"{_S_LOST.ports_powered}/48 on one PSU."
        ),
    ),
}

INTROS = {
    LLDP: (
        L(
            novice="The same closet, with the switch setting aside only what each device asks for",
            plain="Reserving what devices ask for powers more of them on the same outlet",
            standard="LLDP reservation: more ports on the same budget, fewer shed",
            technical="LLDP-negotiated reservation on the same feeds",
            expert="LLDP reservation",
        ),
        SUMMARIES[LLDP],
    ),
    LOW_LINE: (
        L(
            novice="The same closet on a 120-volt outlet from start to finish",
            plain="Left on 120 volts, two supplies cannot power a full switch",
            standard="On the low line two supplies leave 1,479 W: 681 W short of a full switch",
            technical="Low line throughout: 1,479 W vs a 2,160 W port sum",
            expert="Low line: 1,479 W vs 2,160 W",
        ),
        SUMMARIES[LOW_LINE],
    ),
}


def simulate_scenario(scenario: str):
    assert scenario in SCENARIOS
    return simulate(scenario)


def scenario_infos() -> list[ScenarioInfo]:
    infos = []
    for s in SCENARIOS:
        infos.append(ScenarioInfo(
            id=s, title=TITLES[s], summary=SUMMARIES[s],
            ports_powered_on_one_low_supply=_at(s, "plug").ports_powered,
            ports_shed_at_supply_loss=_at(s, "supply-lost").ports_shed,
        ))
    return infos
