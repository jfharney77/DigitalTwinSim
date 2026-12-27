"""Pure engine for two Connectrix DS-7710B switches on two fabrics.

``simulate()`` returns the deterministic trace of a small SAN built the way
small SANs should be: two DS-7710B switches, fabric A and fabric B, that
never talk to each other; every host and every array with one port on each;
host multipathing choosing between them. The trace boots both fabrics, logs
every device in, zones each fabric on its own, runs I/O on two paths, grows
past the base licence (the ninth device's port stays dark until a Ports on
Demand kit is applied), and then loses switch A's power-and-fan unit.
Same purity rule as every other twin here: no FastAPI, no IO, no timers.

The one idea: **the switch is not redundant, the SAN is.** Dell's page
describes "a single integrated power and fan unit", so the twin's reading is
that a DS-7710B whose unit fails stops. It does not matter: every host keeps
its fabric-B path. The counters are computed by small pure functions the
tests pin directly:

* ``port_online(port, switch)``: cabled, licensed, and the switch's unit up.
* ``paths_up(host, switches)``: online paths from a host to its LUN, one per
  switch where the host's port and its array's port are both online and the
  two are zoned together. Multipathing keeps I/O flowing while it is >= 1.
* ``outage(build, failed_switch)``: in-service hosts left with no path when
  one switch stops, for the one-switch, two-fabric and ISL builds.
* ``paths_up(..., zones=...)``: the same, with zoning given as a set of
  ``(host, switch)`` pairs, so a zone can exist on one fabric and not the
  other (the ``half-zoned`` scenario, ``app/scenarios.py``).
* ``pod_needed(devices)``: kits to apply, ``ceil(max(0, devices - 8) / 8)``,
  capped at 2.

Sourced (dell.com product page, read 2026-12-10): 8 ports enabled, up to 24,
Ports on Demand kits of 8; 8/16/32/64 Gb/s, line rates 8.5/14.025/28.05/57.8
Gb/s; one integrated power and fan unit (with "Three integrated fans" as the
heading: an open question); 0-40 °C. Illustrative: the seven hosts and two
arrays, the cabling order, single-initiator zoning, and every elapsed time.
Real multipathing adds path-failover timers and queue behaviour that this
twin does not model.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import Arithmetic, BuildOutcome, FabricState, PortAssignment

# --- the constants -----------------------------------------------------------

#: Dell product page: "Base configuration: 8 ports enabled out of the box".
BASE_PORTS = 8
#: Dell product page: "Up to 24 ports total, expanded with Ports on Demand
#: kits (each kit enables 8 additional ports at either 32G or 64G speed)".
MAX_PORTS = 24
KIT_PORTS = 8
MAX_KITS = (MAX_PORTS - BASE_PORTS) // KIT_PORTS
#: Dell product page: auto-sensing 8, 16, 32 and 64 Gbps; line rates.
SPEEDS_GBPS = [8, 16, 32, 64]
LINE_RATES_GBPS = [8.5, 14.025, 28.05, 57.8]

SWITCH_A = "switch-a"
SWITCH_B = "switch-b"
SWITCHES = (SWITCH_A, SWITCH_B)
FABRIC = {SWITCH_A: "A", SWITCH_B: "B"}

#: Illustrative: two arrays, one front-end port on each fabric, and seven
#: hosts; the seventh arrives later and is the ninth device on each switch.
ARRAYS = ("array-1", "array-2")
HOSTS = tuple(f"host-{i}" for i in range(1, 8))
FIRST_HOSTS = HOSTS[:6]
LATE_HOST = HOSTS[6]
#: Which array each host's LUN lives on.
LUN_ARRAY = {h: ("array-1" if i < 4 else "array-2") for i, h in enumerate(HOSTS)}
#: Cabling order, the same on both switches: arrays first, then hosts.
PORT_OF = {d: n for n, d in enumerate([*ARRAYS, *HOSTS], start=1)}


# --- the data ----------------------------------------------------------------


class Switch(NamedTuple):
    id: str
    fabric: str
    ports_licensed: int
    ports_cabled: int
    unit_ok: bool


class Port(NamedTuple):
    switch: str
    n: int
    device: str


class Path(NamedTuple):
    host: str
    lun: str
    switch: str


# --- the functions ---------------------------------------------------------


def pod_needed(devices: int) -> int:
    """Ports on Demand kits to apply for ``devices`` on one switch:
    ceil(max(0, devices - 8) / 8), capped at 2 (24 ports)."""
    extra = max(0, devices - BASE_PORTS)
    return min(MAX_KITS, -(-extra // KIT_PORTS))


def ports_licensed(kits: int) -> int:
    return min(MAX_PORTS, BASE_PORTS + KIT_PORTS * kits)


def port_licensed(port: Port, switch: Switch) -> bool:
    return port.n <= switch.ports_licensed


def port_online(port: Port, switch: Switch) -> bool:
    """Cabled, licensed, and the switch's power-and-fan unit is up."""
    return port.n <= switch.ports_cabled and port_licensed(port, switch) and switch.unit_ok


def _port(device: str, switch: str) -> Port:
    return Port(switch=switch, n=PORT_OF[device], device=device)


#: Zoning as data: each ``(host, switch)`` pair is one zone, host port with its
#: array port, in that switch's own zone database. ``None`` means every pair.
Zones = frozenset[tuple[str, str]]


def paths_up(
    host: str, switches: tuple[Switch, ...], zoned: bool = True, zones: Zones | None = None,
) -> int:
    """Online paths from ``host`` to its LUN: one per switch where both the
    host's port and its array's port are online, and zoned together."""
    if not zoned:
        return 0
    n = 0
    for sw in switches:
        if zones is not None and (host, sw.id) not in zones:
            continue
        if port_online(_port(host, sw.id), sw) and port_online(_port(LUN_ARRAY[host], sw.id), sw):
            n += 1
    return n


def paths(host: str, switches: tuple[Switch, ...], zones: Zones | None = None) -> list[Path]:
    return [Path(host=host, lun=f"lun-{host}", switch=sw.id) for sw in switches
            if paths_up(host, (sw,), zones=zones) == 1]


def outage(build: str, failed_switch: str | None, hosts: int = len(HOSTS)) -> int:
    """In-service hosts with no path when ``failed_switch`` stops.

    * ``one-switch``: one DS-7710B, every host and array dual-cabled to it.
      Both ports of every host are on the switch that fails.
    * ``two-fabric``: switch A on fabric A, switch B on fabric B. Each host
      loses one port and keeps the other.
    * ``isl``: the same two switches joined by an ISL into one fabric. A
      switch failure costs each host one port, the same as two fabrics.
    """
    if failed_switch is None:
        return 0
    if build == "one-switch":
        return hosts
    if build in ("two-fabric", "isl"):
        return 0
    raise ValueError(build)


def fabric_event_outage(build: str, hosts: int = len(HOSTS)) -> int:
    """In-service hosts with no path when one fabric-wide event (a zoning
    mistake, a bad fabric service) hits the fabric it starts in. Two
    fabrics keep it to one fabric; one switch, or two switches merged by an
    ISL into one fabric, give it every path."""
    if build == "two-fabric":
        return 0
    if build in ("one-switch", "isl"):
        return hosts
    raise ValueError(build)


def build_outcome(build: str) -> BuildOutcome:
    switches = 1 if build == "one-switch" else 2
    lost = 2 if build == "one-switch" else 1
    return BuildOutcome(
        build=build,
        switches=switches,
        ports_lost_per_host=lost,
        paths_left_per_lun=2 - lost,
        hosts_without_a_path_on_switch_failure=outage(build, SWITCH_A),
        hosts_without_a_path_on_fabric_event=fabric_event_outage(build),
    )


BUILDS = ("one-switch", "two-fabric", "isl")

ARITHMETIC = Arithmetic(
    base_ports=BASE_PORTS,
    max_ports=MAX_PORTS,
    kit_ports=KIT_PORTS,
    speeds_gbps=SPEEDS_GBPS,
    line_rates_gbps=LINE_RATES_GBPS,
    hosts=len(HOSTS),
    arrays=len(ARRAYS),
    port_map=[PortAssignment(device=d, port=n) for d, n in PORT_OF.items()],
    builds=[build_outcome(b) for b in BUILDS],
)


def _switches(up: tuple[str, ...], devices: int, kits: int) -> tuple[Switch, ...]:
    return tuple(
        Switch(id=s, fabric=FABRIC[s], ports_licensed=ports_licensed(kits),
               ports_cabled=devices, unit_ok=s in up)
        for s in SWITCHES
    )


def _counters(
    *,
    up: tuple[str, ...],
    cabled: tuple[str, ...],
    kits: int,
    logged_in: bool,
    zoned: bool,
    in_service: tuple[str, ...],
    zones: Zones | None = None,
) -> dict:
    """Every counter of one step, from which switches are up, which devices
    are cabled, the kits applied, and how far the bring-up has got."""
    devices = len(cabled)
    switches = _switches(up, devices, kits)

    def online(sw: Switch) -> list[int]:
        if not logged_in:
            return []
        return sorted(PORT_OF[d] for d in cabled if port_online(_port(d, sw.id), sw))

    per_host = [paths_up(h, switches, zoned, zones) for h in in_service]
    waiting = sum(
        1 for h in cabled if h in HOSTS and h not in in_service
        and any(not port_licensed(_port(h, s.id), s) for s in switches)
    )
    on_a, on_b = online(switches[0]), online(switches[1])

    def zone_count(switch: str, on: list[int]) -> int:
        """Zones in force on a running switch: hosts whose port is online."""
        if not zoned:
            return 0
        return sum(1 for h in cabled if h in HOSTS and PORT_OF[h] in on
                   and (zones is None or (h, switch) in zones))

    return dict(
        switches_up=list(up),
        ports_licensed=ports_licensed(kits),
        ports_cabled=devices,
        pod_kits=kits,
        pod_needed=pod_needed(devices),
        online_ports_a=on_a,
        online_ports_b=on_b,
        logins=len(on_a) + len(on_b),
        zones_a=zone_count(SWITCH_A, on_a),
        zones_b=zone_count(SWITCH_B, on_b),
        hosts_in_service=len(in_service),
        hosts_waiting=waiting,
        paths_up=sum(per_host),
        min_paths_per_lun=min(per_host) if per_host else 0,
        hosts_without_a_path=sum(1 for p in per_host if p == 0),
        hosts_without_a_path_one_switch=outage(
            "one-switch", None if SWITCH_A in up else SWITCH_A, len(in_service)),
    )


_FIRST = (*ARRAYS, *FIRST_HOSTS)
_ALL = (*ARRAYS, *HOSTS)
_SW = [SWITCH_A, SWITCH_B]


def simulate() -> list[FabricState]:
    """Two fabrics from dark to I/O, one Ports on Demand kit, and switch A's
    power-and-fan unit failing with no host left without a path."""
    first_hosts = list(FIRST_HOSTS)
    all_hosts = list(HOSTS)
    arrays = list(ARRAYS)
    return [
        FabricState(
            step=0,
            phase="off",
            label="Two switches, two fabrics, racked and dark",
            description=L(
                novice=(
                    "This is a small storage network, called a SAN, for a "
                    "handful of servers. In the middle are two Dell "
                    "Connectrix DS-7710B switches. A switch here is the box "
                    "that carries data between servers and the storage "
                    "arrays below. Each server has two cables, one to each "
                    "switch, and so does each array. The two switches are "
                    "not connected to each other at all, on purpose: they "
                    "are two separate networks, called fabric A and fabric "
                    "B. Nothing is powered yet."
                ),
                standard=(
                    "Two DS-7710B switches, 1U each, racked and dark. "
                    "Switch A is fabric A and switch B is fabric B; no "
                    "cable joins them. Six hosts and two arrays each have "
                    "one port cabled to each switch: eight devices per "
                    "switch, exactly the eight ports the base licence "
                    "enables (Dell). The design is the lesson: the switch "
                    "is not redundant, the SAN is."
                ),
                expert=(
                    "2 x DS-7710B, dual fabric, no ISL. 6 hosts + 2 arrays, "
                    "one port per fabric each: 8 devices per switch = base "
                    "licence."
                ),
            ),
            active_regions=[],
            elapsed_seconds=0,
            cycle_cost=1,
            **_counters(up=(), cabled=_FIRST, kits=0, logged_in=False,
                        zoned=False, in_service=()),
        ),
        FabricState(
            step=1,
            phase="boot",
            label="Both switches boot, as two separate fabrics",
            description=L(
                novice=(
                    "Both switches are switched on and start their "
                    "software. Each one becomes the whole of its own "
                    "network. Switch A does not know switch B exists, and "
                    "that is the point: anything that goes wrong inside "
                    "one network, a broken switch or a configuration "
                    "mistake, cannot reach the other."
                ),
                standard=(
                    "Both switches power up through their power-and-fan "
                    "units and boot Fabric OS. With no inter-switch link "
                    "(ISL) between them, each forms a fabric of one switch: "
                    "fabric A and fabric B, with separate name servers and "
                    "separate zoning databases. Nothing that happens in "
                    "one can propagate to the other."
                ),
                expert="FOS up on both; two single-switch fabrics, no ISL, independent services.",
            ),
            active_regions=[*_SW, "unit-a", "unit-b"],
            elapsed_seconds=240,
            cycle_cost=3,
            **_counters(up=SWITCHES, cabled=_FIRST, kits=0, logged_in=False,
                        zoned=False, in_service=()),
        ),
        FabricState(
            step=2,
            phase="login",
            label="Eight devices log in to each fabric",
            description=L(
                novice=(
                    "Every server and array port says hello to the switch "
                    "it is plugged into and is given an address on that "
                    "network. Each switch now knows eight devices: six "
                    "servers and two arrays. Those are the eight ports "
                    "that come switched on when you buy the switch."
                ),
                standard=(
                    "Each cabled, licensed port comes up and its device "
                    "performs fabric login (FLOGI), getting an address on "
                    "that switch's fabric. Ports 1-8 online on both "
                    "switches: two array ports and six host ports, which "
                    "is the base licence exactly. 16 logins across the two "
                    "fabrics, eight in each."
                ),
                expert="FLOGI on ports 1-8 per switch; 16 logins total.",
            ),
            active_regions=[*_SW, *first_hosts, *arrays],
            elapsed_seconds=300,
            cycle_cost=2,
            **_counters(up=SWITCHES, cabled=_FIRST, kits=0, logged_in=True,
                        zoned=False, in_service=()),
        ),
        FabricState(
            step=3,
            phase="zoning",
            label="Each fabric is zoned on its own",
            description=L(
                novice=(
                    "Now each network is told who may talk to whom. Every "
                    "server is allowed to reach only its own array, nothing "
                    "else. This list is written twice, once on each "
                    "switch, because the two networks share nothing. That "
                    "is a little more work, and it means a mistake typed "
                    "into one list cannot break the other."
                ),
                standard=(
                    "Each fabric gets its own zone set: single-initiator "
                    "zones, one host port with its array's port. Six zones "
                    "on fabric A, six on fabric B, configured separately "
                    "(SANnav can manage both). Hardware zoning with ACLs is "
                    "on Dell's page. Separate zoning is the cost of two "
                    "fabrics and also the protection: a zoning mistake "
                    "reaches one fabric, not both."
                ),
                expert="Single-initiator zoning, 6 zones per fabric, two independent zone DBs.",
            ),
            active_regions=[*_SW, *first_hosts, *arrays],
            elapsed_seconds=420,
            cycle_cost=2,
            **_counters(up=SWITCHES, cabled=_FIRST, kits=0, logged_in=True,
                        zoned=True, in_service=()),
        ),
        FabricState(
            step=4,
            phase="io",
            label="Six hosts, two paths each",
            description=L(
                novice=(
                    "The servers start reading and writing. Each server "
                    "reaches its storage two ways, once through each "
                    "switch. Software on the server, called multipathing, "
                    "spreads the work over both routes and watches them. "
                    "If one route disappears, it simply uses the other."
                ),
                standard=(
                    "I/O runs. Each host sees its LUN on two paths, one "
                    "through each fabric, and host multipathing uses both. "
                    "paths_up is 2 for every host; hosts without a path is "
                    "0. The counterfactual column is one DS-7710B with "
                    "every host dual-cabled to it: also two paths each, "
                    "for now."
                ),
                expert="6 hosts x 2 paths (A, B). MPIO active on both.",
            ),
            active_regions=[*_SW, *first_hosts, *arrays],
            elapsed_seconds=600,
            cycle_cost=2,
            **_counters(up=SWITCHES, cabled=_FIRST, kits=0, logged_in=True,
                        zoned=True, in_service=FIRST_HOSTS),
        ),
        FabricState(
            step=5,
            phase="grow",
            label="A seventh host is cabled to port 9, and the port stays dark",
            description=L(
                novice=(
                    "A new server arrives and is plugged into the next "
                    "free socket on each switch, number 9. Nothing "
                    "happens. The switch has 24 sockets, but only eight "
                    "are switched on by the licence it was sold with, and "
                    "this is the ninth device. The cable is in; the port "
                    "is off. Plugged in is not the same as allowed."
                ),
                standard=(
                    "Host 7 is cabled to port 9 on each switch: nine "
                    "devices on an eight-port licence. Port 9 stays "
                    "offline on both, so ports cabled (9) and ports "
                    "licensed (8) are two different counters. "
                    "pod_needed(9) = ceil((9 - 8) / 8) = 1 kit. The six "
                    "hosts already in service are untouched."
                ),
                expert="Port 9 cabled, unlicensed: offline. pod_needed(9) = 1.",
            ),
            active_regions=[*_SW, "pod-a", "pod-b", LATE_HOST],
            elapsed_seconds=86_400,
            cycle_cost=2,
            **_counters(up=SWITCHES, cabled=_ALL, kits=0, logged_in=True,
                        zoned=True, in_service=FIRST_HOSTS),
        ),
        FabricState(
            step=6,
            phase="pod",
            label="A Ports on Demand kit enables ports 9 to 16; port 9 comes up",
            description=L(
                novice=(
                    "A licence key is bought and entered on each switch. "
                    "It switches on eight more sockets, 9 to 16, and the "
                    "new server's cable comes to life at once. Nothing was "
                    "unplugged and no other server noticed. Two more kits "
                    "of eight would not fit: the switch tops out at 24."
                ),
                standard=(
                    "One Ports on Demand kit per switch enables ports 9-16 "
                    "(Dell: each kit adds 8, at 32G or 64G). Port 9 comes "
                    "online on both fabrics, host 7 logs in, and a zone is "
                    "added on each fabric. Licensed goes from 8 to 16; one "
                    "more kit reaches the maximum of 24."
                ),
                expert="POD kit 1 per switch: ports 9-16 licensed; port 9 FLOGI, zone added per fabric.",
            ),
            active_regions=[*_SW, "pod-a", "pod-b", LATE_HOST, *arrays],
            elapsed_seconds=86_400 + 900,
            cycle_cost=2,
            **_counters(up=SWITCHES, cabled=_ALL, kits=1, logged_in=True,
                        zoned=True, in_service=FIRST_HOSTS),
        ),
        FabricState(
            step=7,
            phase="io2",
            label="Seven hosts, two paths each",
            description=L(
                novice=(
                    "The new server joins the others: seven servers, each "
                    "with two routes to its storage, one through each "
                    "switch."
                ),
                standard=(
                    "Host 7 is in service: seven hosts, two paths each, 14 "
                    "paths in all. Each switch has 9 ports online of 16 "
                    "licensed and 24 present."
                ),
                expert="7 x 2 paths; 9/16/24 per switch.",
            ),
            active_regions=[*_SW, *all_hosts, *arrays],
            elapsed_seconds=86_400 + 1_200,
            cycle_cost=2,
            **_counters(up=SWITCHES, cabled=_ALL, kits=1, logged_in=True,
                        zoned=True, in_service=HOSTS),
        ),
        FabricState(
            step=8,
            phase="unitfail",
            label="Switch A's power-and-fan unit fails, and switch A stops",
            description=L(
                novice=(
                    "Weeks later, switch A's combined power supply and fan "
                    "unit fails. Dell's page describes one such unit in "
                    "this switch, so with it gone the whole switch stops. "
                    "Every server loses one of its two routes at that "
                    "moment. Every server still has the other one, through "
                    "switch B. Servers with no route: zero. Had all the "
                    "cables gone into one switch, two per server, all seven "
                    "would have lost their storage now."
                ),
                standard=(
                    "Switch A's power-and-fan unit fails. Dell's page says "
                    "the DS-7710B has \"a single integrated power and fan "
                    "unit\" (its heading says \"Three integrated fans\"; "
                    "redundancy is not stated), so the twin's reading is "
                    "that switch A stops. Every fabric-A path drops. "
                    "paths_up is 1 for every host, and hosts without a path "
                    "is 0. The same failure on one switch with every host "
                    "dual-cabled to it leaves all 7 hosts without a path: "
                    "two cables into one switch was never redundancy."
                ),
                expert=(
                    "Unit A fails -> switch A down (reading of Dell's page). "
                    "Fabric A gone; 7 hosts at 1 path; 0 without. One-switch "
                    "build: 7 without."
                ),
            ),
            active_regions=["unit-a", SWITCH_B, *all_hosts, *arrays],
            elapsed_seconds=40 * 86_400,
            cycle_cost=2,
            **_counters(up=(SWITCH_B,), cabled=_ALL, kits=1, logged_in=True,
                        zoned=True, in_service=HOSTS),
        ),
        FabricState(
            step=9,
            phase="failover",
            label="Every host carries on through fabric B",
            description=L(
                novice=(
                    "On each server the multipathing software has noticed "
                    "the dead route and sends everything down the other "
                    "one. Work carries on, through half as many routes. "
                    "Until switch A is repaired there is no spare: if "
                    "switch B failed too, everything would stop. In real "
                    "life the switch-over takes a few seconds of waiting "
                    "on timers, which this twin does not show."
                ),
                standard=(
                    "Host multipathing has failed every LUN over to its "
                    "fabric-B path. I/O continues at half the path count, "
                    "with no redundancy left until switch A returns. Real "
                    "multipathing adds path-failover timers and queueing "
                    "that this twin does not model; it counts paths, not "
                    "I/Os in flight. The wait for the repair is the longest "
                    "stage."
                ),
                expert="MPIO on B only; N+0 until repair. Failover timers not modelled.",
            ),
            active_regions=[SWITCH_B, *all_hosts, *arrays],
            elapsed_seconds=40 * 86_400 + 60,
            cycle_cost=6,
            **_counters(up=(SWITCH_B,), cabled=_ALL, kits=1, logged_in=True,
                        zoned=True, in_service=HOSTS),
        ),
        FabricState(
            step=10,
            phase="steady",
            label="The unit is replaced, switch A returns, two paths again",
            description=L(
                novice=(
                    "A new power and fan unit goes into switch A. It "
                    "starts up, the servers and arrays say hello to it "
                    "again, and every server is back to two routes. At no "
                    "point did any server lose its storage."
                ),
                standard=(
                    "A replacement unit goes in (Dell's page calls it "
                    "hot-swappable), switch A boots, its devices log in "
                    "again against the same zones, and every host is back "
                    "to two paths. Hosts without a path was 0 on every "
                    "step; with one switch it would have been 7 for the "
                    "length of the repair."
                ),
                expert="Unit replaced, fabric A back; 7 x 2 paths. 0 without a path throughout.",
            ),
            active_regions=[*_SW, "unit-a", *all_hosts, *arrays],
            elapsed_seconds=40 * 86_400 + 4 * 3_600,
            cycle_cost=2,
            **_counters(up=SWITCHES, cabled=_ALL, kits=1, logged_in=True,
                        zoned=True, in_service=HOSTS),
        ),
    ]
