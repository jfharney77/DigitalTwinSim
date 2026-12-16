"""Pure engine for a pair of PowerSwitch S5212F-ON switches in one tandem tray.

``simulate()`` returns the deterministic trace of two half-width switches
from dark to one VLT pair serving a small room, an incast burst absorbed by
the packet buffer, a fan fault on one switch, and that whole switch being
replaced while the other carries every server. Same purity rule as every
other twin in this repo: no FastAPI, no IO, no timers.

The one idea is arithmetic a reader can do from the faceplate. Twelve SFP28
ports at 25 GbE is 300 Gb/s down; three QSFP28 ports at 100 GbE is 300 Gb/s
up. One switch on its own is 1:1, non-blocking. The second idea is what
redundancy costs: the link that ties two of them into a VLT pair comes out
of those three uplinks, so the default pair runs at 1.5:1, and a pair link
two ports wide at 3:1. The counters are computed by small pure functions the
tests pin directly:

* ``oversubscription(down, up)`` = down / up.
* ``uplink_after_vlt(link_ports)`` = (3 - link_ports) x 100.
* ``burst_absorb_ms(senders, port_gbps, buffer_mb)`` = buffer x 8 /
  ((senders - 1) x port_gbps): how long a full-rate incast of ``senders``
  ports into one port takes to fill the buffer, if the whole buffer were
  available to that one port. It is an upper bound; per-port limits are
  lower and not published here.
* ``fill_time_ms(ingress, egress, buffer_mb)`` = buffer x 8 / (ingress -
  egress), infinite when ingress does not exceed egress: the same ceiling for
  ports of different speeds. ``plan_buffer`` applies it to one burst into one
  port (``GET /api/buffer``); it is not part of the trace.
* ``servers_down`` counts servers that had a link and now have none. It
  exists to be 0, and is computed from which switches are forwarding.

Sourced figures (dell.com, read 2026-12-10): 12 x 25 GbE SFP28 and 3 x 100
GbE QSFP28, 1.08 Tbps, 32 MB buffer, 906 ns (Dell's data-centre switch
comparison page); "1RU, half-width fixed ports", 880 Mpps (the S5212F-ON
product page). Estimates: the 140 W typical and 304 W maximum, the fixed
supplies and fans and the tandem tray come from Dell's S5200-ON spec sheet
as quoted in the DCI-142 spec; the sheet refused this project's request on
2026-12-10, so they are labelled unverified. Illustrative: the pair-link
width, the twelve-server room, the per-load watts, the burst length and
every elapsed time.
"""

from __future__ import annotations

import math

from .leveling import L
from .models import (
    Arithmetic,
    BufferExample,
    BufferPlan,
    BufferResponse,
    BufferVerdicts,
    FabricState,
)

# --- the constants -----------------------------------------------------------

#: Dell comparison page: "12x 25 GbE SFP28, 3x 100 GbE QSFP28".
SFP28_PORTS = 12
SFP28_GBPS = 25
QSFP28_PORTS = 3
QSFP28_GBPS = 100
#: Dell comparison page: switch capacity "1.08 Tbps". Not the port sum; see
#: ``port_capacity_gbps``.
PUBLISHED_CAPACITY_GBPS = 1_080
#: Dell comparison page: buffer size "32 MB".
BUFFER_MB = 32
#: Unverified (Dell S5200-ON spec sheet as quoted in DCI-142; refused 403 on
#: 2026-12-10): typical and maximum watts.
TYPICAL_WATTS = 140
MAX_WATTS = 304
#: Illustrative: QSFP28 ports per switch given to the VLT pair link. A
#: design choice the reader can change (1 or 2), not Dell guidance.
DEFAULT_VLT_LINK_PORTS = 1
#: Illustrative: the incast. Eleven servers at full rate into a twelfth.
INCAST_SENDERS = 11
#: Illustrative: how long the burst lasts, in milliseconds.
BURST_MS = 0.6
#: Illustrative per-load power model for one switch, inside 0..MAX_WATTS:
#: a base, a little per port up, and a share for load (0..1).
BASE_WATTS = 90
PORT_WATTS = 2
LOAD_WATTS = 40

SWITCH_A = "switch-a"
SWITCH_B = "switch-b"
SWITCHES = (SWITCH_A, SWITCH_B)
#: One server per SFP28 port: each has one port on each switch.
SERVERS = SFP28_PORTS
SERVER_IDS = tuple(f"server-{i:02d}" for i in range(1, SERVERS + 1))
#: The counterfactual room: one S5212F-ON, and it is the one that fails.
SINGLE_SWITCH = SWITCH_B


# --- the arithmetic ----------------------------------------------------------


def oversubscription(down: float, up: float) -> float:
    """Server-facing capacity over uplink capacity. 1.0 is non-blocking."""
    return down / up


def uplink_after_vlt(link_ports: int) -> int:
    """Uplink Gb/s per switch left after ``link_ports`` QSFP28 ports go to
    the VLT pair link."""
    assert 0 <= link_ports <= QSFP28_PORTS
    return (QSFP28_PORTS - link_ports) * QSFP28_GBPS


def burst_absorb_ms(senders: int, port_gbps: float, buffer_mb: float) -> float:
    """Milliseconds a full-rate incast of ``senders`` ports into one port of
    the same speed takes to fill ``buffer_mb`` (decimal megabytes). The
    receiving port drains one sender's worth, so the buffer fills at
    (senders - 1) x port speed. An upper bound: it assumes the whole shared
    buffer is available to one port."""
    assert senders >= 2
    return buffer_mb * 8 / ((senders - 1) * port_gbps)


def fill_time_ms(ingress_gbps: float, egress_gbps: float, buffer_mb: float) -> float:
    """Milliseconds until ``buffer_mb`` is full when traffic for one port
    arrives at ``ingress_gbps`` and the port sends at ``egress_gbps``.
    Infinite when nothing arrives faster than it leaves. An upper bound, for
    the same reason as :func:`burst_absorb_ms`."""
    if ingress_gbps <= egress_gbps:
        return math.inf
    return buffer_mb * 8 / (ingress_gbps - egress_gbps)


#: The planner's two kinds of receiving port, and their speeds.
RECEIVERS = {"server": SFP28_GBPS, "uplink": QSFP28_GBPS}


def max_senders(receiver: str) -> tuple[int, int]:
    """(server ports, uplink ports) that can send into one ``receiver`` on
    one switch: every port of each kind except the receiving one."""
    assert receiver in RECEIVERS
    return (SFP28_PORTS - (receiver == "server"),
            QSFP28_PORTS - (receiver == "uplink"))


_NEVER = L(
    novice=(
        "Traffic arrives no faster than the port can send it on, so no "
        "queue builds up in the switch's memory, however long this goes on. "
        "That is true of this choice of senders only, at a steady rate."
    ),
    standard=(
        "Ingress does not exceed egress, so the buffer does not fill at any "
        "burst length. That holds for this choice of senders at a steady "
        "rate, not for the switch in general."
    ),
    expert="In <= out: no fill at steady rate (this mix only).",
)
_FITS = L(
    novice=(
        "The switch's memory can hold the extra traffic for a burst this "
        "short, at best. Keep the burst going past the fill time and the "
        "port starts to throw data away."
    ),
    standard=(
        "The excess fits the buffer for this burst length, at best. Past "
        "the fill time the port drops."
    ),
    expert="Within buffer (best case); drops past fill time.",
)
_DROPS = L(
    novice=(
        "The burst lasts longer than the switch's memory can cover, so the "
        "switch throws data away, and the sender has to send it again. The "
        "real switch would start doing so no later than this."
    ),
    standard=(
        "The burst outlasts the buffer and the excess is dropped. This is "
        "the least that drops: a real per-port limit fills sooner."
    ),
    expert="Burst > fill time: tail drop (lower bound).",
)

#: What the planner assumes and leaves out, shown beside every answer.
BUFFER_NOTES = [
    L(
        novice=(
            "Every fill time is the longest it could possibly be. It gives "
            "one port the whole 32-megabyte memory. The limit for a single "
            "port is smaller and is not published here."
        ),
        standard=(
            "Every fill time is a ceiling: it gives the whole 32 MB shared "
            "buffer to one port. Per-port and per-queue limits on this ASIC "
            "are not published here."
        ),
        expert="Ceiling: full 32 MB to one port; per-queue limits unpublished.",
    ),
    L(
        novice=(
            "Real networks have ways to tell a sender to slow down instead "
            "of losing data. They are called flow control and congestion "
            "marking. This planner leaves both out. A normal sender also "
            "slows down by itself after a loss, so read these numbers as "
            "what happens in the first few thousandths of a second."
        ),
        standard=(
            "Flow control and congestion marking, which would slow the "
            "sender instead of dropping, are not modelled. A TCP sender "
            "also backs off, so read this as what an unreacted burst does "
            "in its first milliseconds."
        ),
        expert="No PFC/ECN, no TCP back-off: unreacted burst only.",
    ),
    L(
        novice=(
            "An upward sender here means something beyond this switch that "
            "really can push 100 gigabits per second at one server, such as "
            "a large storage or backup server elsewhere in the network."
        ),
        standard=(
            "An upstream sender assumes the far switch can deliver 100 Gb/s "
            "for one host: the case of a storage or backup server upstream."
        ),
        expert="Upstream sender = 100G to one host (storage/backup).",
    ),
]


def plan_buffer(
    servers: int = INCAST_SENDERS,
    uplinks: int = 0,
    receiver: str = "server",
    burst_ms: float = BURST_MS,
) -> BufferPlan:
    """One burst into one port of one switch: ``servers`` 25 GbE ports and
    ``uplinks`` 100 GbE ports send at full rate for ``burst_ms``."""
    most_servers, most_uplinks = max_senders(receiver)
    assert 0 <= servers <= most_servers and 0 <= uplinks <= most_uplinks
    assert burst_ms >= 0
    ingress = servers * SFP28_GBPS + uplinks * QSFP28_GBPS
    egress = RECEIVERS[receiver]
    fill = fill_time_ms(ingress, egress, BUFFER_MB)
    wanted = max(0, ingress - egress) * burst_ms / 8
    dropped = max(0.0, wanted - BUFFER_MB)
    outcome = "never" if math.isinf(fill) else "drops" if dropped > 0 else "fits"
    return BufferPlan(
        receiver=receiver,
        servers=servers,
        uplinks=uplinks,
        burst_ms=burst_ms,
        ingress_gbps=ingress,
        egress_gbps=egress,
        fill_time_ms=None if math.isinf(fill) else round(fill, 3),
        wanted_mb=round(wanted, 2),
        parked_mb=round(min(wanted, BUFFER_MB), 2),
        dropped_mb=round(dropped, 2),
        outcome=outcome,
    )


#: Four mixes into one 25 GbE server port: (label, servers, uplinks).
BUFFER_EXAMPLES = (
    ("11 servers (the trace's burst)", INCAST_SENDERS, 0),
    ("One 100 Gb/s upstream sender", 0, 1),
    ("Two uplinks (a paired switch's)", 0, 2),
    ("11 servers and two uplinks", INCAST_SENDERS, 2),
)


def buffer_response(burst_ms: float = BURST_MS) -> BufferResponse:
    """Every mix of senders into either kind of port for one burst length, so
    the page picks a mix without another request (and a static build needs one
    snapshot per burst length, not one per mix)."""
    plans = []
    for receiver in RECEIVERS:
        most_servers, most_uplinks = max_senders(receiver)
        plans += [
            plan_buffer(servers, uplinks, receiver, burst_ms)
            for servers in range(most_servers + 1)
            for uplinks in range(most_uplinks + 1)
        ]
    return BufferResponse(
        burst_ms=burst_ms,
        buffer_mb=BUFFER_MB,
        plans=plans,
        examples=[
            BufferExample(label=label, plan=plan_buffer(s, u, "server", burst_ms))
            for label, s, u in BUFFER_EXAMPLES
        ],
        verdicts=BufferVerdicts(never=_NEVER, fits=_FITS, drops=_DROPS),
        notes=list(BUFFER_NOTES),
    )


def down_gbps() -> int:
    """Server-facing Gb/s on one switch: every SFP28 port at 25 GbE."""
    return SFP28_PORTS * SFP28_GBPS


def port_capacity_gbps() -> int:
    """Every port at full rate, both directions. 1,200 Gb/s, which is not
    Dell's published 1.08 Tbps; the twin shows both and resolves neither."""
    return 2 * (SFP28_PORTS * SFP28_GBPS + QSFP28_PORTS * QSFP28_GBPS)


def live_links(forwarding: tuple[str, ...]) -> int:
    """Links up per server: one per forwarding switch it is cabled to.
    Every server is cabled to both, one SFP28 port on each."""
    return len(set(forwarding) & set(SWITCHES))


def servers_down(connected: bool, links: int) -> int:
    """Servers that had a link and have none. Every server is cabled alike,
    so the count is all of them or none. A room not yet connected is not
    'down'."""
    return SERVERS if connected and links == 0 else 0


def switch_watts(powered: bool, ports_up: int, load: float) -> int:
    """Illustrative draw of one switch: a base, two watts a port, and a load
    share. 140 W, Dell's typical, at half load with every port up."""
    if not powered:
        return 0
    return round(BASE_WATTS + PORT_WATTS * ports_up + LOAD_WATTS * load)


def arithmetic(vlt_link_ports: int = DEFAULT_VLT_LINK_PORTS) -> Arithmetic:
    return Arithmetic(
        sfp28_ports=SFP28_PORTS,
        sfp28_gbps=SFP28_GBPS,
        qsfp28_ports=QSFP28_PORTS,
        qsfp28_gbps=QSFP28_GBPS,
        servers=SERVERS,
        vlt_link_ports=vlt_link_ports,
        down_gbps=down_gbps(),
        up_gbps_alone=uplink_after_vlt(0),
        up_gbps_paired=uplink_after_vlt(vlt_link_ports),
        oversubscription_alone=oversubscription(down_gbps(), uplink_after_vlt(0)),
        oversubscription_paired=oversubscription(down_gbps(), uplink_after_vlt(vlt_link_ports)),
        port_capacity_gbps=port_capacity_gbps(),
        published_capacity_gbps=PUBLISHED_CAPACITY_GBPS,
        buffer_mb=BUFFER_MB,
        incast_senders=INCAST_SENDERS,
        burst_absorb_ms=round(burst_absorb_ms(INCAST_SENDERS, SFP28_GBPS, BUFFER_MB), 3),
    )


ARITHMETIC = arithmetic()


def _counters(
    *,
    powered: bool,
    up: tuple[str, ...],
    forwarding: tuple[str, ...],
    paired: bool,
    link_ports: int,
    load: float = 0.0,
    buffer_used_mb: float = 0.0,
) -> dict:
    """Every counter of one step, derived from which switches are powered,
    up and forwarding, whether they are a pair, and the pair-link width."""
    connected = bool(forwarding)
    links = live_links(forwarding)
    # Without a pair, a standard LACP bond to two unrelated switches
    # aggregates only the links to one partner: one live link per server.
    usable = links if paired else min(links, 1)
    vlt = link_ports if paired else 0
    up_each = uplink_after_vlt(vlt) if forwarding else 0
    down_each = down_gbps() if forwarding else 0
    both = len(forwarding) == 2
    # QSFP28 ports lit on one forwarding switch: its uplinks, plus its
    # pair-link ports while the peer is forwarding at the other end.
    q_each = QSFP28_PORTS - vlt + (vlt if both else 0)
    a_ports = SFP28_PORTS + q_each if SWITCH_A in forwarding else 0
    return dict(
        switches_up=list(up),
        switches_forwarding=list(forwarding),
        pair_formed=paired,
        ports_up_25=SFP28_PORTS * len(forwarding),
        ports_up_100=q_each * len(forwarding),
        down_gbps=down_each,
        up_gbps=up_each,
        oversubscription=oversubscription(down_each, up_each) if up_each else 0.0,
        vlt_link_ports=vlt,
        servers_dual_homed=SERVERS if usable == 2 else 0,
        servers_single_homed=SERVERS if usable == 1 else 0,
        server_gbps_each=usable * SFP28_GBPS,
        servers_down=servers_down(connected, usable),
        single_switch_servers_down=servers_down(
            connected, 1 if SINGLE_SWITCH in forwarding else 0),
        switch_watts=switch_watts(powered, a_ports, load if SWITCH_A in forwarding else 0.0),
        buffer_used_mb=buffer_used_mb,
        burst_absorb_ms=round(burst_absorb_ms(INCAST_SENDERS, SFP28_GBPS, BUFFER_MB), 3)
        if forwarding else 0.0,
    )


_UP = ["upstream-1", "upstream-2", "uplinks"]
_PAIR = [SWITCH_A, "vlt-link", "heartbeat", SWITCH_B]


def simulate(vlt_link_ports: int = DEFAULT_VLT_LINK_PORTS) -> list[FabricState]:
    """Two half-width switches from dark to a VLT pair, a burst, a fan fault
    on switch B, and switch B replaced whole. ``vlt_link_ports`` (1 or 2) is
    the pair-link width; 1 is the default trace."""
    assert vlt_link_ports in (1, 2)
    k = vlt_link_ports
    up_paired = uplink_after_vlt(k)
    ratio = oversubscription(down_gbps(), up_paired)
    ratio_s = f"{ratio:g}"
    absorb = burst_absorb_ms(INCAST_SENDERS, SFP28_GBPS, BUFFER_MB)
    burst_mb = round((INCAST_SENDERS - 1) * SFP28_GBPS * BURST_MS / 8, 2)
    ports_word = "port" if k == 1 else "ports"
    third = "a third" if k == 1 else "two thirds"
    t_fail = 86_400
    t_out = t_fail + 120
    t_new = t_out + 4 * 3_600
    servers = list(SERVER_IDS)
    return [
        FabricState(
            step=0,
            phase="off",
            label="Two half-width switches in one tandem tray, dark",
            description=L(
                novice=(
                    "Two small network switches sit side by side in one "
                    "slot at the top of a rack. A switch is the box that "
                    "passes data between computers. Each one is only half "
                    "as wide as a normal switch, so a metal shelf called a "
                    "tandem tray holds both in the space of one. Below are "
                    "twelve servers, and each has two network cables: one "
                    "to the left switch and one to the right. Nothing is "
                    "powered yet. This twin is about two things you can "
                    "work out from the front of the box: whether the "
                    "switch can carry everything its servers send, and "
                    "what it costs to have two of them."
                ),
                standard=(
                    "Two PowerSwitch S5212F-ON switches sit in one tandem "
                    "tray, dark. Each is half-width, 1RU, with 12 SFP28 "
                    "ports at 25 GbE and 3 QSFP28 ports at 100 GbE (Dell). "
                    "Twelve servers below each run one 25 GbE cable to each "
                    "switch. The three QSFP28 ports on each switch face up; "
                    "how many of them end up tying the pair together is a "
                    "design choice the twin exposes."
                ),
                expert=(
                    "2 x S5212F-ON (12 x 25G SFP28, 3 x 100G QSFP28) in a "
                    "tandem tray, dark. 12 hosts, one 25G link to each."
                ),
            ),
            active_regions=[],
            elapsed_seconds=0,
            cycle_cost=1,
            **_counters(powered=False, up=(), forwarding=(), paired=False, link_ports=k),
        ),
        FabricState(
            step=1,
            phase="power",
            label="Fixed supplies and fans come up",
            description=L(
                novice=(
                    "Both switches are switched on. Each has its own power "
                    "supplies and fans built in. They are fixed parts: on "
                    "bigger switches you can slide a broken fan or power "
                    "supply out and put a new one in while the switch "
                    "runs, but on this small switch you cannot. If one of "
                    "them breaks, the whole switch is the replacement part. "
                    "Remember that; it comes back later."
                ),
                standard=(
                    "Both switches power on. Each draws from its own two "
                    "supplies, AC or DC, and cools with its own fans; "
                    "Dell's S5200-ON sheet calls the power supply and fans "
                    "fixed on the S5212F-ON (unverified here: the sheet "
                    "refused this project's request). A fixed part has no "
                    "field swap. If a fan dies, the remedy is the whole "
                    "switch, and the pair is what keeps the room up while "
                    "that happens."
                ),
                expert=(
                    "Power on. Fixed PSUs and fans per the S5200-ON sheet "
                    "(unverified): FRU is the switch."
                ),
            ),
            active_regions=["power-a", "power-b"],
            elapsed_seconds=5,
            cycle_cost=1,
            **_counters(powered=True, up=(), forwarding=(), paired=False, link_ports=k),
        ),
        FabricState(
            step=2,
            phase="nos",
            label="Each switch boots its network OS",
            description=L(
                novice=(
                    "Each switch starts its operating system, the software "
                    "that decides where data goes. Dell sells this model as "
                    "an open networking switch, which means the owner can "
                    "choose which operating system to put on it. This twin "
                    "uses Dell's own, SmartFabric OS10. The two switches "
                    "start up separately. They do not know about each "
                    "other yet, and no server can use them."
                ),
                standard=(
                    "Each switch boots its network OS; Dell lists the "
                    "S5212F-ON under Open Networking, and this twin runs "
                    "SmartFabric OS10. Two independent switches, ports not "
                    "yet forwarding. The E3200 twin follows a switch's boot "
                    "in detail."
                ),
                expert="OS10 boots on both; standalone, ports down.",
            ),
            active_regions=[SWITCH_A, SWITCH_B],
            elapsed_seconds=180,
            cycle_cost=2,
            **_counters(powered=True, up=SWITCHES, forwarding=(), paired=False, link_ports=k),
        ),
        FabricState(
            step=3,
            phase="ports",
            label="One switch alone: 300 Gb/s down, 300 Gb/s up, 1:1",
            description=L(
                novice=(
                    "Every port on both switches comes up, and here is the "
                    "sum this switch is built around. Twelve server ports "
                    "at 25 gigabits per second each is 300. Three upward "
                    "ports at 100 each is also 300. So if all twelve "
                    "servers send as fast as they can, all at once, out of "
                    "the room, the switch can pass every bit of it. "
                    "Engineers call that 1:1, or non-blocking. The two "
                    "switches are not a pair yet, though. A server cannot "
                    "combine a cable to one switch with a cable to an "
                    "unrelated switch, so each server uses only one of its "
                    "two cables."
                ),
                standard=(
                    "All ports come up on both switches, each standalone "
                    "with all three QSFP28 ports as uplinks. Per switch: "
                    "12 x 25 = 300 Gb/s down, 3 x 100 = 300 Gb/s up, so "
                    "oversubscription is 300 / 300 = 1:1, computed from the "
                    "port counts. On paper nothing in the box is "
                    "oversubscribed. Without a pair, a server's LACP bond "
                    "only aggregates links to one partner, so every server "
                    "runs on one 25 GbE link: two cables, not yet "
                    "redundancy."
                ),
                expert=(
                    "Standalone: 300G down / 300G up = 1.0. No VLT, so each "
                    "host's LAG aggregates to one system ID: 1 x 25G live."
                ),
            ),
            active_regions=[*_UP, SWITCH_A, SWITCH_B, *servers],
            elapsed_seconds=240,
            cycle_cost=2,
            **_counters(powered=True, up=SWITCHES, forwarding=SWITCHES, paired=False, link_ports=k,
                        load=0.1),
        ),
        FabricState(
            step=4,
            phase="vlt",
            label=f"The pair link takes {k} QSFP28 {ports_word} per switch: {ratio_s}:1",
            description=L(
                novice=(
                    f"The two switches now join into a pair, so that every "
                    f"server can use both of its cables as one connection. "
                    f"To stay in step they need a cable between them, and "
                    f"on this switch the only ports fast enough are the "
                    f"three upward ones. In this twin {k} of the three on "
                    f"each switch becomes the pair link. That leaves "
                    f"{up_paired} gigabits per second going up, against "
                    f"300 coming in from the servers. The switch is no "
                    f"longer 1:1; it is {ratio_s}:1. That is the price of "
                    f"having two: {third} of the upward capacity now ties "
                    f"the pair together instead of leaving the room."
                ),
                standard=(
                    f"The switches form a VLT domain. The pair link (VLTi) "
                    f"comes up on {k} QSFP28 {ports_word} per switch, and a "
                    f"heartbeat runs over out-of-band management. That "
                    f"leaves uplink_after_vlt({k}) = (3 - {k}) x 100 = "
                    f"{up_paired} Gb/s up per switch against 300 down: "
                    f"{ratio_s}:1. The pair answers LACP with one shared "
                    f"identity, so every server's two cables now form one "
                    f"50 Gb/s bond. Redundancy spent {third} of the uplink. "
                    f"The width of the pair link is a design choice, not a "
                    f"Dell figure."
                ),
                expert=(
                    f"VLT up: VLTi on {k} x 100G per peer, backup over OOB. "
                    f"Up {up_paired}G vs down 300G = {ratio_s}. Hosts LAG 2 x 25G."
                ),
            ),
            active_regions=[*_UP, *_PAIR, *servers],
            elapsed_seconds=300,
            cycle_cost=2,
            **_counters(powered=True, up=SWITCHES, forwarding=SWITCHES, paired=True, link_ports=k,
                        load=0.1),
        ),
        FabricState(
            step=5,
            phase="serve",
            label="Twelve servers, two links each, through both switches",
            description=L(
                novice=(
                    "The room is at work. Each server's two cables act as "
                    "one 50-gigabit connection, half through each switch. "
                    "Each switch draws about 140 watts, roughly a bright "
                    "old light bulb and a half, which is the typical figure "
                    "Dell quotes. Nothing here is waiting for anything; the "
                    "uplinks have room to spare at this load."
                ),
                standard=(
                    "Steady service: twelve servers dual-homed, 50 Gb/s "
                    "each through both switches, every counter computed "
                    "from which switches forward. Switch A draws about "
                    "140 W at half load, the typical figure in Dell's sheet "
                    "(unverified here; the per-load model is illustrative)."
                ),
                expert="12 hosts x 2 x 25G. ~140 W per switch at half load (illustrative).",
            ),
            active_regions=[*_UP, *_PAIR, *servers],
            elapsed_seconds=600,
            cycle_cost=2,
            **_counters(powered=True, up=SWITCHES, forwarding=SWITCHES, paired=True, link_ports=k,
                        load=0.5, buffer_used_mb=0.5),
        ),
        FabricState(
            step=6,
            phase="burst",
            label=f"Eleven servers send to one at once; the buffer absorbs {burst_mb:g} MB",
            description=L(
                novice=(
                    f"Now a traffic jam. Eleven servers all send to the "
                    f"same twelfth server at the same moment, at full "
                    f"speed. That one server's cable can only take a "
                    f"twelfth of what is arriving, so the switch holds the "
                    f"rest in its memory, a 32-megabyte packet buffer, "
                    f"until the cable can take it. This burst lasts "
                    f"{BURST_MS:g} thousandths of a second and parks "
                    f"{burst_mb:g} MB. Had it gone on for about "
                    f"{absorb:.2f} thousandths of a second, the whole "
                    f"buffer would have been full and the switch would "
                    f"start dropping data. The 1:1 sum on the front of the "
                    f"box says nothing about this: a jam into one port "
                    f"happens however many uplinks there are."
                ),
                standard=(
                    f"Incast: {INCAST_SENDERS} servers at 25 Gb/s into one "
                    f"25 Gb/s port (the worst case, with every flow hashed "
                    f"to the same member). The buffer fills at (11 - 1) x "
                    f"25 = 250 Gb/s. burst_absorb_ms(11, 25, 32) = 32 x 8 / "
                    f"250 = {absorb:.3f} ms is how long it could last "
                    f"before Dell's 32 MB buffer is full, an upper bound "
                    f"that assumes the whole shared buffer is available to "
                    f"one port. This {BURST_MS:g} ms burst parks "
                    f"{burst_mb:g} MB and drops nothing. Oversubscription "
                    f"is about uplinks; incast is about one port."
                ),
                expert=(
                    f"Incast 11:1 at 25G; fill 250 Gb/s; 32 MB / 250 Gb/s = "
                    f"{absorb:.3f} ms ceiling (shared-buffer upper bound). "
                    f"{BURST_MS:g} ms burst -> {burst_mb:g} MB, no drop."
                ),
            ),
            active_regions=[*_PAIR, *servers],
            elapsed_seconds=900,
            cycle_cost=2,
            **_counters(powered=True, up=SWITCHES, forwarding=SWITCHES, paired=True, link_ports=k,
                        load=1.0, buffer_used_mb=burst_mb),
        ),
        FabricState(
            step=7,
            phase="fail",
            label="A fan fails on switch B; the whole switch has to go",
            description=L(
                novice=(
                    "A day later, one of switch B's fans stops. On a bigger "
                    "switch someone would slide the broken fan out and a "
                    "new one in. On this one the fans are built in, so the "
                    "only fix is a whole new switch. Switch B is shut down "
                    "before it overheats. Every server loses one of its two "
                    "cables at that moment, and every server stays "
                    "connected through switch A. The count of servers with "
                    "no connection at all stays at zero. If this room had "
                    "only one switch, and it was this one, all twelve "
                    "would be offline now."
                ),
                standard=(
                    "A day in, a fan fails on switch B. The fans are fixed "
                    "(per the unverified S5200-ON sheet), so the remedy is "
                    "a whole-switch swap, and switch B is shut down before "
                    "it overheats. Every bond loses its member on B and "
                    "carries on through switch A: servers down is 0, "
                    "computed from one switch still forwarding. The same "
                    "fault in a room on one S5212F-ON would take all twelve "
                    "servers offline until the replacement arrived."
                ),
                expert=(
                    "B fan fault; fixed fans, so FRU = switch; B shut down. "
                    "All LAGs drop to one member; serversDown 0 vs 12 "
                    "single-switch."
                ),
            ),
            active_regions=[*_UP, SWITCH_A, "power-b", *servers],
            elapsed_seconds=t_fail,
            cycle_cost=2,
            **_counters(powered=True, up=(SWITCH_A,), forwarding=(SWITCH_A,), paired=True, link_ports=k,
                        load=0.5, buffer_used_mb=0.5),
        ),
        FabricState(
            step=8,
            phase="serve-degraded",
            label="Switch A carries the room alone, every server at half its bandwidth",
            description=L(
                novice=(
                    "For the next few hours, until the new switch arrives, "
                    "switch A carries the whole room alone. Every server "
                    "still works, at 25 gigabits instead of 50, half what "
                    "it had. And there is no spare left: if switch A "
                    "failed now, everything would stop. Switch A's upward "
                    "capacity has not grown back either, because its pair "
                    "port is still set aside for a partner that is not "
                    "there. That is the honest cost of the arrangement: "
                    "nobody goes offline, everyone goes slower, and the "
                    "room has no second chance until the swap."
                ),
                standard=(
                    f"Switch A carries all twelve servers on one 25 GbE "
                    f"link each: half their bandwidth, servers down 0. "
                    f"Switch A still runs {down_gbps()} Gb/s down against "
                    f"{up_paired} up, {ratio_s}:1, because its pair-link "
                    f"{ports_word} {'is' if k == 1 else 'are'} configured "
                    f"for a peer that is gone. Until the swap the room has "
                    f"no redundancy left; the replacement wait is the "
                    f"longest stage in the trace (four hours, "
                    f"illustrative)."
                ),
                expert=(
                    f"N+0 on A: 12 x 25G, {up_paired}G up ({ratio_s}), "
                    f"serversDown 0. Exposure lasts until the RMA swap."
                ),
            ),
            active_regions=[*_UP, SWITCH_A, *servers],
            elapsed_seconds=t_out,
            cycle_cost=6,
            **_counters(powered=True, up=(SWITCH_A,), forwarding=(SWITCH_A,), paired=True, link_ports=k,
                        load=0.5, buffer_used_mb=0.5),
        ),
        FabricState(
            step=9,
            phase="replace",
            label="A new switch B goes into the tray and rejoins the pair",
            description=L(
                novice=(
                    "The replacement arrives. Someone slides the old switch "
                    "B out of the tray and the new one in, plugs its "
                    "cables into the same ports, and loads the saved "
                    "settings. It starts up, finds switch A over the pair "
                    "link, and joins the pair again. One by one each "
                    "server's second cable comes back to life, and nothing "
                    "had to be switched off on switch A's side of the tray "
                    "for any of it."
                ),
                standard=(
                    "The replacement S5212F-ON goes into switch B's half of "
                    "the tandem tray, takes the same cables and the saved "
                    "configuration, boots, and rejoins the VLT domain over "
                    "the pair link. Its server ports come back and every "
                    "bond regains its second member. Switch A never stopped "
                    "forwarding."
                ),
                expert=(
                    "Swap B in the tray, restore config, VLT rejoin; LAGs "
                    "back to 2 members. A never stopped."
                ),
            ),
            active_regions=[*_UP, *_PAIR, "power-b", "tray", *servers],
            elapsed_seconds=t_new,
            cycle_cost=3,
            **_counters(powered=True, up=SWITCHES, forwarding=SWITCHES, paired=True, link_ports=k,
                        load=0.5, buffer_used_mb=0.5),
        ),
        FabricState(
            step=10,
            phase="steady",
            label="Whole again, and no server went down",
            description=L(
                novice=(
                    f"The room is back to normal: every server on two "
                    f"cables, 50 gigabits each. Over the whole story the "
                    f"number of servers with no connection never rose above "
                    f"zero, even while a whole switch was out of the rack. "
                    f"The price was paid in two places: {third} of each "
                    f"switch's upward capacity, all the time, for the pair "
                    f"link, and half of every server's bandwidth for the "
                    f"hours switch B was gone."
                ),
                standard=(
                    f"Steady: twelve servers dual-homed, {ratio_s}:1 per "
                    f"switch, servers down 0 on every step, including the "
                    f"one with a switch out of the tray. The ledger of "
                    f"redundancy: {third} of each switch's uplink, always, "
                    f"for the pair link; half of every server's bandwidth "
                    f"while switch B was away. One switch alone would have "
                    f"been 1:1 and would have taken the room down."
                ),
                expert=(
                    f"Whole. serversDown 0 throughout; cost = {k}/3 of uplink "
                    f"always + 50% host BW during the swap."
                ),
            ),
            active_regions=[*_UP, *_PAIR, *servers],
            elapsed_seconds=t_new + 600,
            cycle_cost=1,
            **_counters(powered=True, up=SWITCHES, forwarding=SWITCHES, paired=True, link_ports=k,
                        load=0.5, buffer_used_mb=0.5),
        ),
    ]
