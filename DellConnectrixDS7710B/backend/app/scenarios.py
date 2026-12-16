"""Failure scenarios of the two-fabric trace. Pure, like the engine.

``half-zoned``: host 7 arrives and is zoned on fabric A only. Every port light
is right, every host does I/O and ``hosts_without_a_path`` reads 0; the only
warnings are a fewest-paths count of 1 and an empty cell in the path check.
Switch A then stops, host 7 loses its storage, and the zone is added on
fabric B while A is still down.

The steps before the mistake are the default trace's own. Every counter comes
from ``engine._counters`` and every path check cell from ``engine.paths``, with
zoning given as a set of ``(host, switch)`` pairs. The host count, the mistake
and every elapsed time are illustrative.
"""

from __future__ import annotations

from .engine import (
    ARRAYS,
    FIRST_HOSTS,
    HOSTS,
    LATE_HOST,
    LUN_ARRAY,
    SWITCH_A,
    SWITCH_B,
    SWITCHES,
    Zones,
    _counters,
    _switches,
    paths,
    simulate,
)
from .leveling import L
from .models import FabricState, PathCheck, PathStatus, ScenarioInfo, ScenarioState

HALF_ZONED = "half-zoned"
SCENARIOS = (HALF_ZONED,)

#: The zones at first bring-up: six hosts, on both switches.
FIRST_ZONES: Zones = frozenset((h, s) for h in FIRST_HOSTS for s in SWITCHES)
#: After the mistake: host 7's zone was entered on switch A and not on B.
HALF_ZONES: Zones = FIRST_ZONES | {(LATE_HOST, SWITCH_A)}
#: After the repair of the configuration: the pair that was missing.
FULL_ZONES: Zones = HALF_ZONES | {(LATE_HOST, SWITCH_B)}


def _zones_of(phase: str) -> Zones:
    if phase in ("off", "boot", "login"):
        return frozenset()
    if phase in ("zoning", "io", "grow"):
        return FIRST_ZONES
    if phase in ("pod", "io2", "unitfail", "hostdown"):
        return HALF_ZONES
    return FULL_ZONES


def path_checks(state: FabricState, zones: Zones) -> list[PathCheck]:
    """The path check table for one step: for each host and fabric, is there
    a path now, would there be one if the switch were up, or neither?"""
    switches = _switches(tuple(state.switches_up), state.ports_cabled, state.pod_kits)

    def cell(host: str, index: int) -> PathStatus:
        sw = switches[index]
        if paths(host, (sw,), zones):
            return "path"
        if paths(host, (sw._replace(unit_ok=True),), zones):
            return "switch-down"
        return "none"

    return [PathCheck(host=h, fabric_a=cell(h, 0), fabric_b=cell(h, 1)) for h in HOSTS]


def _state(base: FabricState) -> ScenarioState:
    zones = _zones_of(base.phase)
    return ScenarioState(
        **base.model_dump(),
        zones_configured_a=sum(1 for _, s in zones if s == SWITCH_A),
        zones_configured_b=sum(1 for _, s in zones if s == SWITCH_B),
        path_checks=path_checks(base, zones),
    )


def _step(
    step: int, phase: str, label: str, description: str, lit: list[str],
    elapsed: int, cost: int, up: tuple[str, ...],
) -> FabricState:
    return FabricState(
        step=step, phase=phase, label=label, description=description,
        active_regions=lit, elapsed_seconds=elapsed, cycle_cost=cost,
        **_counters(up=up, cabled=(*ARRAYS, *HOSTS), kits=1, logged_in=True,
                    zoned=True, in_service=HOSTS, zones=_zones_of(phase)),
    )


def _half_zoned() -> list[ScenarioState]:
    both = SWITCHES
    b_only = (SWITCH_B,)
    all_hosts = list(HOSTS)
    arrays = list(ARRAYS)
    day, fail = 86_400, 40 * 86_400
    steps = [
        *simulate()[:6],  # off, boot, login, zoning, io, grow: nothing wrong yet
        _step(
            6, "pod",
            "The kit goes in, and host 7 is zoned on fabric A only",
            L(
                novice=(
                    "The licence key is entered on both switches and the new "
                    "server's sockets come to life. Then someone writes the "
                    "rule that lets the new server reach its storage. They "
                    "write it on switch A and never write it on switch B. "
                    "Nothing complains. The lights on both switches are lit, "
                    "and the server can read and write, through switch A "
                    "alone."
                ),
                standard=(
                    "One Ports on Demand kit per switch brings port 9 up on "
                    "both fabrics, and host 7 logs in to both. Its zone is "
                    "added to fabric A's zone set and not to fabric B's: each "
                    "fabric keeps its own zone database, so nothing copies it "
                    "across. Host 7 starts I/O on one path. Seven zones on A, "
                    "six on B."
                ),
                expert="POD on both; host-7 zoned on A only. Zone sets 7/6, FLOGI on both.",
            ),
            [*SWITCHES, "pod-a", "pod-b", LATE_HOST, *arrays],
            day + 900, 2, both,
        ),
        _step(
            7, "io2",
            "Seven hosts run I/O, and everything looks right",
            L(
                novice=(
                    "All seven servers are working. Every socket light is "
                    "right, and the count of servers that cannot reach their "
                    "storage is zero. One number is not right: the fewest "
                    "routes any server has is 1, not 2. The table under the "
                    "map shows which: server 7 has nothing in the switch B "
                    "column. This is the moment to notice, before anyone "
                    "touches switch A."
                ),
                standard=(
                    "Nine ports online on each switch, seven hosts doing I/O, "
                    "hosts without a path 0. The one counter that shows the "
                    "fault is fewest paths per LUN: 1. The path check table "
                    "names it, one empty cell at host 7 on fabric B. A port "
                    "light says a device is logged in, not that it is zoned "
                    "to anything. Read the table before any maintenance."
                ),
                expert="Ports 9/9, 7 hosts in I/O, 0 pathless, min paths 1. Missing: (host-7, B).",
            ),
            [*SWITCHES, *all_hosts, *arrays],
            day + 1_200, 2, both,
        ),
        _step(
            8, "unitfail",
            "Switch A's power-and-fan unit fails, and host 7 loses its storage",
            L(
                novice=(
                    "Weeks later, switch A's combined power and fan unit "
                    "fails and the switch stops. Six servers carry on through "
                    "switch B. Server 7 cannot: nobody ever told switch B it "
                    "may reach its storage. One server has no route at all, "
                    "although the lights for it on switch B are on, just as "
                    "they were a moment before."
                ),
                standard=(
                    "Switch A stops, on the same reading of Dell's page as the "
                    "default trace; any cause would do. Six hosts continue on "
                    "fabric B. Host 7 has no zone there, so hosts without a "
                    "path is 1, although port 9 on switch B is online and was "
                    "a step earlier."
                ),
                expert="A down. host-7: 0 paths (no zone on B); port 9 on B still online.",
            ),
            ["unit-a", SWITCH_B, *all_hosts, *arrays],
            fail, 2, b_only,
        ),
        _step(
            9, "hostdown",
            "One host is down, and switch B's zone set shows why",
            L(
                novice=(
                    "The person on call checks server 7. Its cable is in, its "
                    "socket on switch B is lit and switch B knows it is "
                    "there. What is missing is the rule that lets it talk to "
                    "its storage. Comparing the two switches' lists finds it: "
                    "switch A's list has seven rules and switch B's has six."
                ),
                standard=(
                    "Cabling, port and login on fabric B are all good, so the "
                    "fault is above them: fabric B's zone set holds six zones "
                    "where fabric A's holds seven. A cable never fitted or an "
                    "array that does not present the LUN on fabric B would "
                    "leave the same hole; this twin models only the zone."
                ),
                expert="B: link and FLOGI fine, zone absent (6 vs 7). Cabling/LUN masking not modelled.",
            ),
            [SWITCH_B, LATE_HOST, LUN_ARRAY[LATE_HOST]],
            fail + 60, 3, b_only,
        ),
        _step(
            10, "zonefix",
            "The zone is added on fabric B, and host 7 is back",
            L(
                novice=(
                    "The missing rule is added on switch B while switch A is "
                    "still broken. Server 7 finds its storage again at once. "
                    "Nothing had to be bought, plugged in or swapped: the "
                    "cable and the socket were ready all along."
                ),
                standard=(
                    "Host 7's zone is added to fabric B's zone set and "
                    "activated, with switch A still down. Its path comes up "
                    "through switch B and hosts without a path returns to 0. "
                    "No hardware changes. Every host now has exactly one path "
                    "until switch A is repaired."
                ),
                expert="Zone added and activated on B; 0 pathless, all hosts N+0.",
            ),
            [SWITCH_B, LATE_HOST, LUN_ARRAY[LATE_HOST]],
            fail + 900, 2, b_only,
        ),
        _step(
            11, "failover",
            "Every host carries on through fabric B",
            L(
                novice=(
                    "All seven servers now work through switch B while a "
                    "replacement part for switch A is on its way. There is no "
                    "spare route until it arrives."
                ),
                standard=(
                    "Seven hosts on fabric B, one path each, waiting for the "
                    "replacement unit. The repair order matters: the missing "
                    "zone came first because it needed no part, then the "
                    "hardware."
                ),
                expert="7 hosts x 1 path on B; awaiting unit A.",
            ),
            [SWITCH_B, *all_hosts, *arrays],
            fail + 960, 6, b_only,
        ),
        _step(
            12, "steady",
            "Switch A returns, and every host has two paths",
            L(
                novice=(
                    "Switch A is repaired and comes back with its own list, "
                    "which already had all seven rules. Every server has two "
                    "routes, including server 7 for the first time. The habit "
                    "to keep is simple: before working on either switch, "
                    "check that every server shows a route in both columns."
                ),
                standard=(
                    "A replacement unit goes in and switch A returns with its "
                    "seven zones. Every host has two paths, host 7 for the "
                    "first time. The check that would have prevented the "
                    "outage is the path table: a path in both columns for "
                    "every host before either switch is touched."
                ),
                expert="A back, 7x2 paths. Pre-maintenance gate: every host has both paths.",
            ),
            [*SWITCHES, "unit-a", *all_hosts, *arrays],
            fail + 4 * 3_600, 2, both,
        ),
    ]
    return [_state(s) for s in steps]


def simulate_scenario(scenario: str) -> list[ScenarioState]:
    """The trace of one scenario id from ``SCENARIOS``."""
    if scenario == HALF_ZONED:
        return _half_zoned()
    raise ValueError(scenario)


INTROS = {
    HALF_ZONED: (
        "Zoned on one fabric only",
        L(
            novice=(
                "Two separate networks only protect a server if both were set "
                "up for it. Here a new server is given its access rule on "
                "switch A and not on switch B. It works normally, so nobody "
                "notices, until switch A stops. Watch the fewest routes per "
                "server and the table under the map."
            ),
            standard=(
                "Two fabrics are only redundant if both were configured. Host "
                "7 is zoned on fabric A and missed on fabric B, and looks "
                "healthy until fabric A stops. A missed cable or an array that "
                "does not present the LUN on fabric B would end the same way; "
                "the scenario models the zone."
            ),
            expert="host-7 zoned on A only; latent until A is lost. Zoning model only.",
        ),
    ),
}


def scenario_infos() -> list[ScenarioInfo]:
    failed = next(s for s in _half_zoned() if s.phase == "unitfail")
    return [
        ScenarioInfo(
            id=HALF_ZONED,
            title="Host 7 zoned on one fabric only",
            summary=L(
                novice=(
                    "A new server's access rule is written on one switch and "
                    "forgotten on the other. It looks fine until the first "
                    "switch stops."
                ),
                standard=(
                    "One zone missed on fabric B. Nothing looks wrong until "
                    "switch A stops."
                ),
                expert="(host-7, B) unzoned; latent single path.",
            ),
            hosts_without_a_path_at_unit_failure=failed.hosts_without_a_path,
        ),
    ]
