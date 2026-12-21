"""The other builds of the rack, as scenarios of ``/api/pair``. Pure.

The default trace is the VLT pair with the pair link on two 100 GbE ports
per switch. Each scenario is the same engine run with a different build
from ``app.budget.BUILDS``; none of them changes the default trace. The
numbers in each ``ScenarioInfo`` are read off the scenario's own run.
"""

from __future__ import annotations

from .budget import BUILD_BY_ID, DEFAULT_BUILD, build_budget
from .engine import ratio_text, simulate
from .leveling import L
from .models import ScenarioInfo

ONE_SWITCH = "one-switch"
ONE_LINK = "vlt-pair-100g-one-link"
VLTI_25G = "vlt-pair-25g"
SCENARIOS = (ONE_SWITCH, ONE_LINK, VLTI_25G)
assert DEFAULT_BUILD.id not in SCENARIOS and all(s in BUILD_BY_ID for s in SCENARIOS)

_B = {s: build_budget(BUILD_BY_ID[s]) for s in SCENARIOS}
_R = {s: ratio_text(_B[s].ratio) for s in SCENARIOS}

TITLES = {
    ONE_SWITCH: "One switch, no pair",
    ONE_LINK: "Pair link on one 100 GbE port",
    VLTI_25G: "Pair link on two 25 GbE server ports (to confirm)",
}

SUMMARIES = {
    ONE_SWITCH: L(
        novice=(
            "The cheaper rack: one switch, with all four upward ports "
            f"leading out. It gets the best sum this box offers, {_R[ONE_SWITCH]} "
            "to 1. Then it has to restart for a software update, and every "
            "server in the rack is cut off until it is back."
        ),
        plain=(
            f"One switch with all four uplinks on the spines: {_R[ONE_SWITCH]}:1, "
            "the lowest ratio a full rack gets. A reload takes all 24 "
            "servers off the network."
        ),
        standard=(
            f"One S5224F-ON, all four QSFP28 ports on the spines: "
            f"{_B[ONE_SWITCH].down_gbps} / {_B[ONE_SWITCH].up_gbps} = "
            f"{_R[ONE_SWITCH]}:1. No peer, so the upgrade reload is an "
            "outage for every server."
        ),
        technical=(
            f"Single ToR, {_B[ONE_SWITCH].down_gbps}G/{_B[ONE_SWITCH].up_gbps}G "
            f"= {_R[ONE_SWITCH]}, hosts single-homed. Activation reload "
            "isolates the rack."
        ),
        expert=f"Single ToR: {_R[ONE_SWITCH]}, reload = rack outage.",
    ),
    ONE_LINK: L(
        novice=(
            "A pair that spends less: only one of each switch's four upward "
            "ports becomes the cable between the two. Three are left for "
            f"the way out, so each switch is {_R[ONE_LINK]} to 1. The catch "
            "is that the pair now hangs on a single cable."
        ),
        plain=(
            "A pair with a one-port pair link. Three uplinks per switch "
            f"remain: {_B[ONE_LINK].up_gbps} Gb/s, {_R[ONE_LINK]}:1. If that "
            "one cable fails, the pair link is gone."
        ),
        standard=(
            f"VLT pair with the pair link on one QSFP28 port per switch: "
            f"{_B[ONE_LINK].down_gbps} / {_B[ONE_LINK].up_gbps} = "
            f"{_R[ONE_LINK]}:1. A quarter of the uplink ports instead of "
            "half, and a pair link with no second member."
        ),
        technical=(
            f"VLTi 1 x 100G per peer: {_B[ONE_LINK].up_gbps}G up, "
            f"{_R[ONE_LINK]}. Single-member VLTi: a link fault leaves only "
            "the backup heartbeat."
        ),
        expert=f"VLTi 1 x 100G: {_R[ONE_LINK]}, single-member VLTi.",
    ),
    VLTI_25G: L(
        novice=(
            "A pair that keeps all four upward ports for the way out, by "
            "running the cables between the two switches on two of the "
            f"small server ports instead. The rack then holds "
            f"{_B[VLTI_25G].servers} servers, not 24. This project has not "
            "read Dell's rules on whether those ports may be used this "
            "way, so the build is a question to check."
        ),
        plain=(
            "A pair with the pair link on two 25-gigabit server ports per "
            f"switch. All four uplinks stay: {_B[VLTI_25G].servers} servers, "
            f"{_R[VLTI_25G]}:1. Not checked against Dell's VLT rules."
        ),
        standard=(
            f"VLT pair with the pair link on two SFP28 ports per switch: "
            f"{_B[VLTI_25G].servers} x 25 = {_B[VLTI_25G].down_gbps} Gb/s "
            f"down against {_B[VLTI_25G].up_gbps} up, {_R[VLTI_25G]}:1, and "
            "two fewer servers per switch. To confirm: the OS10 VLT "
            "guide's port rules were not read."
        ),
        technical=(
            f"VLTi 2 x 25G per peer (unconfirmed vs OS10 guide): "
            f"{_B[VLTI_25G].down_gbps}G/{_B[VLTI_25G].up_gbps}G = "
            f"{_R[VLTI_25G]}, {_B[VLTI_25G].servers} hosts, 50G of VLTi."
        ),
        expert=f"VLTi 2 x 25G (unconfirmed): {_R[VLTI_25G]}, {_B[VLTI_25G].servers} hosts.",
    ),
}

INTROS = {
    ONE_SWITCH: (
        L(
            novice="The same rack on one switch: the best sum, and nothing to fall back on",
            plain="One switch: the lowest ratio, and an outage at every reload",
            standard="One switch is 1.5:1, and its reload takes the rack down",
            technical="Single ToR: 1.5:1, no host redundancy, reload isolates the rack",
            expert="Single ToR: 1.5, reload = outage",
        ),
        SUMMARIES[ONE_SWITCH],
    ),
    ONE_LINK: (
        L(
            novice="A pair that gives up one upward port per switch instead of two",
            plain="A one-port pair link: 2:1, on a single cable",
            standard="A one-port pair link leaves 300 Gb/s up: 2:1, with no second member",
            technical="VLTi on 1 x 100G per peer: 2:1, single-member VLTi",
            expert="VLTi 1 x 100G: 2.0",
        ),
        SUMMARIES[ONE_LINK],
    ),
    VLTI_25G: (
        L(
            novice="A pair that keeps all four upward ports and gives up two servers",
            plain="Pair link on server ports: all four uplinks kept, 22 servers",
            standard="Pair link on two SFP28 ports: 1.375:1 and 22 servers, to confirm",
            technical="VLTi on 2 x 25G per peer: 550G/400G = 1.375, unconfirmed vs OS10",
            expert="VLTi 2 x 25G: 1.375, 22 hosts (unconfirmed)",
        ),
        SUMMARIES[VLTI_25G],
    ),
}


def simulate_scenario(scenario: str):
    assert scenario in SCENARIOS
    return simulate(scenario)


def scenario_infos() -> list[ScenarioInfo]:
    infos = []
    for s in SCENARIOS:
        trace = simulate(s)
        serving = next(st for st in trace if st.phase == "serve")
        reload = next(st for st in trace if st.phase == "reload")
        infos.append(ScenarioInfo(
            id=s, title=TITLES[s], summary=SUMMARIES[s],
            oversub=serving.oversub,
            servers_down_at_reload=reload.servers_down,
            confirmed=BUILD_BY_ID[s].vlti_on != "25g",
        ))
    return infos
