"""The other build of the row, as a scenario of ``/api/oob``. Pure.

The default trace gives each server one iDRAC port. The scenario gives each
server a second management port and reruns the same engine; it does not
change the default trace. The numbers in the ``ScenarioInfo`` are read off
the scenario's own run.
"""

from __future__ import annotations

from .budget import BUILD_BY_ID, DEFAULT_BUILD, endpoints, ports_spare, ports_used, racks_per_switch
from .engine import simulate
from .leveling import L
from .models import ScenarioInfo

SECOND_BMC = "second-bmc-port"
SCENARIOS = (SECOND_BMC,)
assert DEFAULT_BUILD.id not in SCENARIOS and all(s in BUILD_BY_ID for s in SCENARIOS)

_RACK = BUILD_BY_ID[SECOND_BMC].rack
_PER, _RACKS = endpoints(_RACK), racks_per_switch(_RACK)
_USED, _FREE = ports_used(_RACK), ports_spare(_RACK)
_PER0, _RACKS0 = endpoints(), racks_per_switch()

TITLES = {SECOND_BMC: "A second management port on every server"}

SUMMARIES = {
    SECOND_BMC: L(
        novice=(
            "Some servers have two management sockets: the usual one, and "
            "another for an add-in card that has its own small computer, or "
            "one kept as a fallback. Give every server two and each rack "
            f"needs {_PER} sockets on the management switch instead of "
            f"{_PER0}. One switch then covers {_RACKS} racks, not "
            f"{_RACKS0}, and the third rack in the picture needs a switch "
            "of its own. Nothing about speed or power changed. Only the "
            "count did."
        ),
        plain=(
            f"Two management ports per server: {_PER} ports a rack, so one "
            f"switch covers {_RACKS} racks ({_USED} of 48 ports, {_FREE} "
            "spare) and rack 3 goes to another switch. Bandwidth and "
            "power are as before."
        ),
        standard=(
            "Each server presents a second management port (a DPU's own "
            "BMC, or a second port kept as a fallback): 8 x 2 + 2 + 2 + 1 "
            f"= {_PER} endpoints a rack. 48 / {_PER} is {_RACKS} whole racks, "
            f"{_USED} ports used and {_FREE} spare, against {_RACKS0} "
            f"racks at {_PER0}. Rack 3 is managed by another switch and "
            "drawn dim. The second port is an illustration, not a Dell "
            "requirement."
        ),
        technical=(
            f"Dual management ports per host: {_PER}/rack, "
            f"{_RACKS} racks/switch, {_USED}/48 used, {_FREE} spare "
            f"(was {_RACKS0} racks at {_PER0})."
        ),
        expert=f"2 mgmt ports/host: {_PER}/rack, {_RACKS} racks, {_FREE} spare.",
    ),
}

INTROS = {
    SECOND_BMC: (
        L(
            novice="Two management sockets per server, and one switch covers one rack fewer",
            plain="A second port per server: 21 ports a rack, two racks per switch",
            standard="A second management port per server takes one switch from three racks to two",
            technical="Dual management ports: 21 endpoints a rack, 42 of 48 ports, 2 racks",
            expert="2 mgmt ports/host: 42/48, 2 racks",
        ),
        SUMMARIES[SECOND_BMC],
    ),
}


def simulate_scenario(scenario: str):
    assert scenario in SCENARIOS
    return simulate(scenario)


def scenario_infos() -> list[ScenarioInfo]:
    infos = []
    for s in SCENARIOS:
        serving = next(st for st in simulate(s) if st.phase == "uplinks")
        infos.append(ScenarioInfo(
            id=s, title=TITLES[s], summary=SUMMARIES[s],
            endpoints_per_rack=serving.endpoints_per_rack,
            racks=serving.racks,
            ports_free=serving.ports_free,
        ))
    return infos
