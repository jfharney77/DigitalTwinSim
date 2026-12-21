"""The other builds of the switch, as scenarios of ``/api/optics``. Pure.

The default trace is I/O-to-PSU airflow with four 20 W optics on a 200 to
240 V feed. Each scenario is the same engine run with a different build
from ``app.budget.BUILDS``; none of them changes the default trace. The
numbers in each ``ScenarioInfo`` are read off the scenario's own run.
"""

from __future__ import annotations

from .budget import (
    ALL_PORT_WATTS,
    BUILD_BY_ID,
    DEFAULT_BUILD,
    HIGH_POWER_PORTS,
    HIGH_POWER_WATTS,
    accepted,
    check_ports,
    over_budget,
)
from .engine import simulate
from .leveling import L
from .models import ScenarioInfo

REVERSE_AIRFLOW = "reverse-airflow"
FIFTH_OPTIC = "fifth-20w-optic"
LOW_LINE = "low-line"
SECOND_FAN = "second-fan-fault"
SCENARIOS = (REVERSE_AIRFLOW, FIFTH_OPTIC, LOW_LINE, SECOND_FAN)
assert DEFAULT_BUILD.id not in SCENARIOS and all(s in BUILD_BY_ID for s in SCENARIOS)


def _check(s: str):
    b = BUILD_BY_ID[s]
    checks = check_ports(b.port_watts, b.airflow)
    return over_budget(checks), sum(c.watts for c in checks if accepted(c)), sum(b.port_watts)


_REV_OVER, _REV_W, _REV_ASKED = _check(REVERSE_AIRFLOW)
_FIFTH_OVER, _FIFTH_W, _FIFTH_ASKED = _check(FIFTH_OPTIC)
_HP, _AP, _K = HIGH_POWER_WATTS, ALL_PORT_WATTS, HIGH_POWER_PORTS

TITLES = {
    REVERSE_AIRFLOW: "The same optics, fans reversed",
    FIFTH_OPTIC: "A fifth 20 W optic",
    LOW_LINE: "The same switch on 100 to 127 V",
    SECOND_FAN: "A second fan fails",
}

SUMMARIES = {
    REVERSE_AIRFLOW: L(
        novice=(
            "The same switch and the same 32 optics, but ordered with its "
            "fans blowing from the power supplies toward the sockets. Some "
            "rows of racks need that. The sockets now sit in air that the "
            f"rest of the switch has already warmed, and Dell takes away "
            f"the four {_HP}-watt places. All {_REV_OVER} of those optics "
            f"are refused, and {_REV_W} watts of the {_REV_ASKED} plugged "
            "in are powered. Dell's exact limit for this direction was not "
            "read, so the rest are marked as something to confirm."
        ),
        plain=(
            f"The same faceplate on PSU-to-I/O airflow. The {_REV_OVER} "
            f"optics at {_HP} W are refused: {_REV_W} W powered of "
            f"{_REV_ASKED} W plugged in. The others are marked to confirm, "
            "because Dell's limit for reverse airflow was not read."
        ),
        standard=(
            f"The default faceplate on PSU-to-I/O airflow. The {_K}-port "
            f"{_HP} W allowance is stated for I/O to PSU only (quoted), so "
            f"all {_REV_OVER} optics at {_HP} W are refused: {_REV_W} W "
            f"powered of {_REV_ASKED} W asked, 28 links. The reverse "
            "threshold in watts was not read, so the 28 optics at "
            f"{_AP} W are marked to confirm."
        ),
        technical=(
            f"PSU-to-I/O, same port map: {_REV_OVER} x {_HP} W refused, "
            f"{_REV_W}/{_REV_ASKED} W, 28 links. 28 x {_AP} W flagged to "
            "confirm (threshold unread)."
        ),
        expert=f"PSU-to-I/O: {_REV_OVER} refused, {_REV_W} W, 28 to confirm.",
    ),
    FIFTH_OPTIC: L(
        novice=(
            f"The normal switch, with one more {_HP}-watt optic than Dell "
            f"allows. Four are accepted. The fifth is refused and its "
            f"socket has no link, so the switch runs with 31 ports "
            f"working. It powers {_FIFTH_W} watts of the {_FIFTH_ASKED} "
            "plugged in."
        ),
        plain=(
            f"I/O-to-PSU airflow with five optics at {_HP} W. Dell allows "
            f"four. The fifth is refused: 31 links, {_FIFTH_W} W powered "
            f"of {_FIFTH_ASKED} W plugged in."
        ),
        standard=(
            f"I/O-to-PSU airflow with five optics over {_AP} W against "
            f"Dell's allowance of {_K} (quoted). The fifth is refused: "
            f"{_K} x {_HP} + 27 x {_AP} = {_FIFTH_W} W powered of "
            f"{_FIFTH_ASKED} W asked, {_FIFTH_OVER} refused, 31 links."
        ),
        technical=(
            f"I/O-to-PSU, 5 x {_HP} W vs {_K} allowed: 1 refused, "
            f"{_FIFTH_W}/{_FIFTH_ASKED} W, 31 links."
        ),
        expert=f"5 x {_HP} W vs {_K}: 1 refused, {_FIFTH_W} W.",
    ),
    LOW_LINE: L(
        novice=(
            "The same switch in a room wired for 100 to 127 volts, as many "
            "small rooms in North America are. Both power supplies are "
            "fitted, but Dell says that at this voltage they do not back "
            "each other up. The optics check is the same. The difference "
            "comes when one supply is pulled: the switch goes dark and "
            "every link drops until it is back."
        ),
        plain=(
            "The default switch on a 100 to 127 V feed. Dell says the two "
            "supplies are not redundant there. The optics check does not "
            "change. Pulling one supply powers the switch off and all 32 "
            "links drop."
        ),
        standard=(
            "The default build on a 100 to 127 V feed, which Dell (quoted) "
            "calls non-redundant. The optics check is unchanged: 500 W, 0 "
            "refused. The supply fault is not: one supply pulled is a "
            "power-off, and all 32 links are down until the switch has "
            "booted again."
        ),
        technical=(
            "100 to 127 V: non-redundant (quoted). Optics unchanged "
            "(500 W, 0 refused). PSU pull = switch off, 32 links down, "
            "cold boot on restore."
        ),
        expert="Low line: non-redundant; PSU pull = outage.",
    ),
    SECOND_FAN: L(
        novice=(
            "The normal switch, but a second fan stops before the first "
            "broken one is replaced. Dell promises the switch runs on six "
            "of its seven fans. Five is outside that promise. This project "
            "could not read what the switch does then, so the twin marks "
            "the cooling as outside the rating and changes nothing else."
        ),
        plain=(
            "The default switch with two fans failed. Dell states six "
            "plus one spare, so five is outside the rating. What the "
            "switch does then was not read, so the twin only marks it."
        ),
        standard=(
            "The default build with a second fan module failing before the "
            "first is replaced: five of seven against Dell's 6+1 (quoted). "
            "The switch's response was not read from any Dell document, so "
            "the twin marks cooling as outside the rating and models no "
            "derating."
        ),
        technical=(
            "5/7 fans vs 6+1 (quoted): outside the rating. Platform "
            "response unread; no derating or shutdown modelled."
        ),
        expert="5/7 fans: outside 6+1, response unread.",
    ),
}

INTROS = {
    REVERSE_AIRFLOW: (
        L(
            novice="The same switch with its fans the other way round takes none of the big optics",
            plain="Fans reversed: the four 20 W optics are refused",
            standard="Reverse airflow refuses every 20 W optic: 420 W on 28 ports",
            technical="PSU-to-I/O: 4 x 20 W refused, 420 W of 500 W asked, 28 to confirm",
            expert="PSU-to-I/O: 4 refused, 420 W",
        ),
        SUMMARIES[REVERSE_AIRFLOW],
    ),
    FIFTH_OPTIC: (
        L(
            novice="One big optic more than Dell allows, and one socket stays dark",
            plain="Five 20 W optics: four fit, the fifth is refused",
            standard="Dell allows four ports of 20 W; the fifth optic is refused",
            technical="I/O-to-PSU, 5 x 20 W vs an allowance of 4: 1 refused, 485 W",
            expert="5 x 20 W vs 4: 1 refused",
        ),
        SUMMARIES[FIFTH_OPTIC],
    ),
    LOW_LINE: (
        L(
            novice="Two power supplies that are not a spare for each other on a low-voltage feed",
            plain="On 100 to 127 V, pulling one supply turns the switch off",
            standard="On 100 to 127 V the supplies are non-redundant: one pulled is a power-off",
            technical="Low line: non-redundant per Dell (quoted); PSU pull drops 32 links",
            expert="Low line: PSU pull = outage",
        ),
        SUMMARIES[LOW_LINE],
    ),
    SECOND_FAN: (
        L(
            novice="Two fans stop, which is one more than Dell promises the switch can lose",
            plain="Two fans failed: outside Dell's six plus one",
            standard="A second fan fails: five of seven is outside Dell's 6+1",
            technical="5/7 fans vs 6+1 (quoted): outside the rating, response unread",
            expert="5/7 fans: outside 6+1",
        ),
        SUMMARIES[SECOND_FAN],
    ),
}


def simulate_scenario(scenario: str):
    assert scenario in SCENARIOS
    return simulate(scenario)


def scenario_infos() -> list[ScenarioInfo]:
    infos = []
    for s in SCENARIOS:
        trace = simulate(s)
        served = next(st for st in trace if st.phase == "traffic")
        pulled = next(st for st in trace if st.phase == "psufault")
        infos.append(ScenarioInfo(
            id=s, title=TITLES[s], summary=SUMMARIES[s],
            optics_over_budget=served.optics_over_budget,
            optics_watts=served.optics_watts,
            links_up_after_supply_loss=pulled.links_up,
        ))
    return infos
