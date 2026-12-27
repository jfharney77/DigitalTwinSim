"""Pure fabric engine for the Connectrix ED-DCX7 director.

``simulate()`` returns the deterministic trace of three hosts and two array
ports joining a Fibre Channel fabric and then exchanging I/O through it. Same
purity rule as every other twin in this repo: no FastAPI, no IO, no timers —
the frontend owns the playback clock, and each ``FabricState`` is plain data.
``cycle_cost`` marks the long stage (the director's boot and power-on
self-test) so the UI dwells on it.

The idea this twin exists to teach: **a device must log in before it can
speak, and may speak only to what it was zoned with.** Being cabled to a
Fibre Channel fabric grants nothing. A port performs fabric login (FLOGI) and
is given an address; it registers with the name server; it asks who is out
there and is told only about members of its own zones; it performs port login
(PLOGI) to a target; and only then does I/O flow, one buffer-to-buffer credit
per frame.

The rule is small enough to live here as pure functions the tests pin
directly:

* ``zoned(a, b)`` — two ports may talk if and only if some zone names both.
* ``visible_targets(host)`` — what the name server tells a host: the targets
  it is zoned with, and nothing else.
* ``deliver(offers)`` — every frame offered is either delivered (zoned) or
  discarded (not zoned). ``frames_outside_zone`` is what ``deliver`` reports
  as delivered across a zone boundary, and the trace offers one such frame on
  purpose, from a host that is logged in, registered and zoned elsewhere.
  Run with ``enforce=False`` the same offer is delivered, which is how the
  tests know the zero is being tested and not assumed.
* ``transmit(credits, wanted)`` — a port sends ``min(credits, wanted)``
  frames; the rest wait. This is the same lossless-by-construction rule as
  the Quantum-X800 InfiniBand twin, and its cost shows up in the same place:
  when one device is slow to return credits, a neighbour sharing its array
  port waits (``victim_stall_micros_per_sec``).

Rates, stall times and the clock are illustrative. Which port's hardware
performs the zone check, and how far quarantine relieves a shared array
port, are stated as this twin's reading where the sources do not say.
"""

from __future__ import annotations

from .leveling import L
from .models import FabricState, Zone

# --- the cast ----------------------------------------------------------------

HOSTS = ["host-h1", "host-h2", "host-h3"]
TARGETS = ["stor-s1", "stor-s2"]
DEVICES = [*HOSTS, *TARGETS]
PORT_BLADES = ["blade-hosts", "blade-storage"]
CORES = ["core-c1", "core-c2"]
DATA_PATH = [*PORT_BLADES, *CORES]
CONTROL = ["cp-active", "cp-standby"]
SERVICES = ["svc-login", "svc-nameserver", "svc-zoning"]
MANAGER = "sannav"
CHASSIS = "power-cooling"

#: The active zone set. Default zoning is "no access": two ports with no zone
#: in common may not exchange frames.
ZONES: dict[str, tuple[str, ...]] = {
    "db_powermax": ("host-h1", "stor-s1"),
    "vm_powerstore": ("host-h2", "stor-s2"),
    "test_powerstore": ("host-h3", "stor-s2"),
}

#: The frame the trace offers across a zone boundary: the test host, logged
#: in and zoned to the PowerStore port, sends a port login to the PowerMax.
PROBE = ("host-h3", "stor-s1", 1)

#: Illustrative healthy rates, Gb/s per zoned pair.
BASE_GBPS: dict[tuple[str, str], float] = {
    ("host-h1", "stor-s1"): 40.0,
    ("host-h2", "stor-s2"): 30.0,
    ("host-h3", "stor-s2"): 10.0,
}
#: The slow-drain device, its trickle, and the flow it holds up (the one
#: that shares its array port).
SLOW_DEVICE = "host-h3"
SLOW_GBPS = 1.0
VICTIM = ("host-h2", "stor-s2")
#: Illustrative: microseconds per second the victim waits for a credit.
VICTIM_STALL_MICROS = 700_000


# --- the rule ----------------------------------------------------------------


def zoned(a: str, b: str, zones: dict[str, tuple[str, ...]] | None = None) -> bool:
    """True when some zone names both ports. A port is not zoned with itself."""
    zs = ZONES if zones is None else zones
    return a != b and any(a in members and b in members for members in zs.values())


def visible_targets(
    host: str, zones: dict[str, tuple[str, ...]] | None = None
) -> list[str]:
    """What the name server answers when ``host`` asks who is out there."""
    return [t for t in TARGETS if zoned(host, t, zones)]


def deliver(
    offers: list[tuple[str, str, int]],
    zones: dict[str, tuple[str, ...]] | None = None,
    enforce: bool = True,
) -> dict[str, int]:
    """Sort offered frames into delivered in zone, delivered outside any
    shared zone, and discarded. With enforcement on, nothing is delivered
    outside a zone; ``enforce=False`` is the counterfactual the tests use."""
    out = {"in_zone": 0, "outside_zone": 0, "discarded": 0}
    for src, dst, frames in offers:
        if zoned(src, dst, zones):
            out["in_zone"] += frames
        elif enforce:
            out["discarded"] += frames
        else:
            out["outside_zone"] += frames
    return out


def transmit(credits: int, wanted: int) -> tuple[int, int]:
    """Frames a port sends and frames left waiting: it never sends more than
    the credits it holds."""
    sent = max(0, min(credits, wanted))
    return sent, max(0, wanted - sent)


def sent_without_credit(credits: int, wanted: int) -> int:
    """Frames sent beyond the credits held. Zero for every input."""
    sent, _ = transmit(credits, wanted)
    return max(0, sent - max(0, credits))


def stalled_rate(base_gbps: float, stall_micros_per_sec: int) -> float:
    """A flow that waits ``stall`` microseconds of every second moves the
    rest of the second."""
    return round(base_gbps * (1 - stall_micros_per_sec / 1_000_000), 3)


def frames_per_second(gbps: float) -> int:
    """Full-size frames a rate carries: 2,112-byte payload plus 36 bytes of
    header, CRC and delimiters."""
    return int(gbps * 1e9 / 8 / 2148)


ZONE_LIST = [Zone(name=n, members=list(m)) for n, m in ZONES.items()]


def _key(pair: tuple[str, str]) -> str:
    return f"{pair[0]}>{pair[1]}"


def _flows(slow: bool, quarantined: bool) -> dict[tuple[str, str], float]:
    """Per-pair rates. A slow device trickles; until it is quarantined, the
    flow sharing its array port stalls with it."""
    flows = dict(BASE_GBPS)
    if slow:
        for pair in flows:
            if SLOW_DEVICE in pair:
                flows[pair] = SLOW_GBPS
        if not quarantined:
            flows[VICTIM] = stalled_rate(BASE_GBPS[VICTIM], VICTIM_STALL_MICROS)
    return flows


def _traffic(
    *, probe: bool = False, slow: bool = False, quarantined: bool = False,
    discarded_before: int = 0,
) -> dict:
    """The counters of one traffic step, computed from the offers."""
    flows = _flows(slow, quarantined)
    offers = [(a, b, frames_per_second(g)) for (a, b), g in flows.items()]
    if probe:
        offers.append(PROBE)
    result = deliver(offers)
    # Every port sends what its credits allow and no more.
    credit_breaches = sum(
        sent_without_credit(credits=frames, wanted=frames) for _, _, frames in offers
    )
    return dict(
        flow_gbps={_key(p): g for p, g in flows.items()},
        io_gbps=round(sum(flows.values()), 3),
        frames_outside_zone=result["outside_zone"],
        frames_discarded_by_zoning=discarded_before + result["discarded"],
        frames_sent_without_credit=credit_breaches,
        victim_stall_micros_per_sec=(
            VICTIM_STALL_MICROS if slow and not quarantined else 0
        ),
    )


_QUIET = dict(
    flow_gbps={},
    io_gbps=0.0,
    frames_outside_zone=0,
    frames_discarded_by_zoning=0,
    frames_sent_without_credit=0,
    victim_stall_micros_per_sec=0,
)


def simulate(slowdrain_model: str = "constant", scenario: str = "slow") -> list[FabricState]:
    """The whole trace, as data.

    ``slowdrain_model="constant"`` (the default) is the trace as it has always
    been: three illustrative constants for slow drain and a full recovery at
    quarantine. ``"credits"`` derives the last three steps from buffer-to-
    buffer credits (``app/slowdrain.py``, DCI-148); ``scenario="stuck"``
    makes the slow host stop draining altogether. Both are served by
    ``GET /api/slowdrain`` only."""
    if slowdrain_model == "constant" and scenario == "slow":
        return _constant_trace()
    from .credits_trace import credit_trace

    return credit_trace(_constant_trace(), scenario)


def _constant_trace() -> list[FabricState]:
    """The trace as built before DCI-148, byte for byte."""
    n_zones = len(ZONES)
    n_sessions = sum(len(visible_targets(h)) for h in HOSTS)
    probe = _traffic(probe=True)
    carried = probe["frames_discarded_by_zoning"]

    return [
        FabricState(
            step=0,
            phase="off",
            label="Racked and cabled, dark",
            description=L(
                novice=(
                    "Everything is installed and nothing is on. The tall "
                    "box in the middle is the director, the switch for the "
                    "storage network. On the left are three servers and on "
                    "the right are connections to two storage arrays, each "
                    "joined to the director by a fibre-optic cable. Notice "
                    "that the cables are already in place. If this were a "
                    "simple cable between a server and a disk, being "
                    "plugged in would be enough. Here it is the start of a "
                    "longer process, and until that process finishes no "
                    "server can reach any storage."
                ),
                plain=(
                    "The director is racked, its blades are seated and "
                    "every host and array port is cabled to a port blade, "
                    "but nothing is powered. The cabling is finished and "
                    "that grants nothing: no port has an address, nothing is "
                    "registered and no host can reach any target yet."
                ),
                standard=(
                    "The ED-DCX7-8B is racked with its port blades, core "
                    "routing blades and control processors seated, and "
                    "three hosts and two array ports are cabled to it. "
                    "Nothing is powered. The cabling is complete, and in "
                    "Fibre Channel that grants nothing: no port has an "
                    "address, nothing is registered, and every counter is "
                    "zero."
                ),
                technical=(
                    "Chassis populated (2 CP, 2 CR64-8, FC64-48 blades), "
                    "five N_Ports cabled, no power. No FCIDs, empty name "
                    "server, no sessions."
                ),
                expert="Cabled, dark. No FCIDs, no sessions.",
            ),
            active_regions=[],
            devices_logged_in=0, names_registered=0, zones_active=0, port_logins=0,
            elapsed_seconds=0,
            cycle_cost=1,
            **_QUIET,
        ),
        FabricState(
            step=1,
            phase="boot",
            label="The director boots and tests every blade",
            description=L(
                novice=(
                    "Power is applied and the director starts itself up. "
                    "The two control blades start the director's operating "
                    "system, called Fabric OS; one becomes the active one "
                    "and the other stands by in case it fails. Then the "
                    "director tests itself: every port blade and both core "
                    "blades run a check called a power-on self-test before "
                    "they are allowed to carry anything. This is the "
                    "longest wait in the whole sequence, several minutes, "
                    "and it happens before a single server has been "
                    "noticed. One more thing is loaded here: the list of "
                    "zones, the rules about who may talk to whom, with the "
                    "default set to nobody."
                ),
                plain=(
                    "Power on. Both control processors boot Fabric OS and "
                    "settle into active and standby, then every port blade "
                    "and both core blades run power-on self-test. It is the "
                    "longest stage of the trace, minutes long, and no "
                    "device port is enabled until it passes. The saved zone "
                    "configuration is loaded, with default zoning set to no "
                    "access."
                ),
                standard=(
                    "Power on. Both control processors boot Fabric OS and "
                    "settle into active and standby, and the port blades "
                    "and core routing blades run power-on self-test (POST) "
                    "before any port is enabled. This is the longest stage "
                    "in the trace, minutes on a populated chassis "
                    "(illustrative here), and it is paid once, by the "
                    "fabric, before any device is heard. The saved zone "
                    "configuration loads with it; default zoning is no "
                    "access, so a port in no zone can reach nothing."
                ),
                technical=(
                    "CPs boot FOS, elect active/standby and sync; POST on "
                    "FC64-48 and CR64-8 blades before ports enable. Max "
                    "dwell of the trace (duration illustrative). Zone "
                    "config loaded; default zone no access."
                ),
                expert="FOS boot, HA sync, blade POST. Longest stage. Default zone: no access.",
            ),
            active_regions=[CHASSIS, *CONTROL, *DATA_PATH],
            devices_logged_in=0, names_registered=0, zones_active=0, port_logins=0,
            elapsed_seconds=600,
            cycle_cost=6,
            **_QUIET,
        ),
        FabricState(
            step=2,
            phase="link",
            label="Links come up: light, speed, and nothing else yet",
            description=L(
                novice=(
                    "Now each cable comes alive. The port at each end of a "
                    "cable sees the other's laser light, and the two agree "
                    "on the fastest speed they both support, here 64 "
                    "gigabits a second. All five devices do this at the "
                    "same time. It looks like being connected, and on an "
                    "ordinary office network it more or less would be. Here "
                    "it is not. A device with a working link still has no "
                    "address on the storage network, and the director will "
                    "not pass along anything it tries to send to another "
                    "device."
                ),
                plain=(
                    "Each device link initialises: the two ports detect "
                    "light, negotiate the highest common speed (64 Gb/s "
                    "here; the blade also runs 32, 16, 10 and 8) and "
                    "synchronise. All five links come up together. A link "
                    "that is up has no address and no permissions. Nothing "
                    "a device sends is forwarded yet."
                ),
                standard=(
                    "Each device link initialises: the ports at both ends "
                    "detect light, negotiate the highest speed they share "
                    "(64 Gb/s here; the 48-port blade also runs 32, 16, 10 "
                    "and 8 Gb/s) and reach synchronisation. All five links "
                    "come up together. That is the physical layer and "
                    "nothing more. A port with a working link has no "
                    "address, the fabric does not know its name, and no "
                    "frame it sends to another device would be forwarded."
                ),
                technical=(
                    "Link init on five F_Ports: speed negotiation to 64G "
                    "(57.8 Gb/s line rate, FEC), sync. Ports online, no "
                    "FLOGI yet: no FCID, nothing forwarded."
                ),
                expert="Five F_Ports up at 64G. No FLOGI, no FCIDs.",
            ),
            active_regions=[CHASSIS, *DEVICES, *PORT_BLADES],
            devices_logged_in=0, names_registered=0, zones_active=0, port_logins=0,
            elapsed_seconds=620,
            cycle_cost=2,
            **_QUIET,
        ),
        FabricState(
            step=3,
            phase="flogi",
            label="Fabric login: an address and a credit count",
            description=L(
                novice=(
                    "The first thing each device says is addressed to the "
                    "network itself: a request to join, called a fabric "
                    "login. In it the device gives its World Wide Name, a "
                    "permanent identifier built into its adapter, a bit "
                    "like a serial number. The director answers with two "
                    "things. One is an address, which the device will use "
                    "from now on. The other is a number of credits. A "
                    "credit is permission to send one piece of data, called "
                    "a frame, and stands for one free space waiting at the "
                    "other end of the cable. A device with no credits left "
                    "has to stop and wait. All five devices now have an "
                    "address, and still none of them knows the others "
                    "exist."
                ),
                plain=(
                    "Each port sends fabric login (FLOGI) to the fabric's "
                    "login server, giving its World Wide Name (WWN), the "
                    "permanent 64-bit identifier of the adapter port. The "
                    "reply assigns a 24-bit address and tells each end how "
                    "many buffer-to-buffer credits it holds: one credit is "
                    "permission to send one frame, backed by one free "
                    "receive buffer at the far end of the link. Five ports "
                    "are logged in. None knows about the others yet."
                ),
                standard=(
                    "Each port sends fabric login (FLOGI) to the login "
                    "server at the well-known address FFFFFE, carrying its "
                    "World Wide Name (WWN), the permanent 64-bit identifier "
                    "of the adapter port. The accept assigns a 24-bit Fibre "
                    "Channel address and exchanges buffer-to-buffer credit: "
                    "each end of the link learns how many frames it may "
                    "have outstanding, one credit per free receive buffer "
                    "at the other end. Five ports are now logged in to the "
                    "fabric. They have addresses and credits and no "
                    "knowledge of one another."
                ),
                technical=(
                    "FLOGI to FFFFFE with port and node WWN; LS_ACC assigns "
                    "the FCID and carries BB_Credit and receive data field "
                    "size in the common service parameters. Five N_Ports "
                    "logged in. Served by the active CP."
                ),
                expert="FLOGI x5 to FFFFFE: FCIDs and BB_Credit assigned.",
            ),
            active_regions=[CHASSIS, *DEVICES, *PORT_BLADES, "cp-active", "svc-login"],
            devices_logged_in=len(DEVICES), names_registered=0, zones_active=0,
            port_logins=0,
            elapsed_seconds=625,
            cycle_cost=2,
            **_QUIET,
        ),
        FabricState(
            step=4,
            phase="nameserver",
            label="Name server: every port registers who it is",
            description=L(
                novice=(
                    "The storage network keeps a directory, called the name "
                    "server, and every device now signs in to it. Each one "
                    "records its name, its new address, and what kind of "
                    "storage conversation it can hold. The servers register "
                    "as devices that start conversations and the storage "
                    "ports as devices that answer them. Nobody has looked "
                    "anything up yet. This step only fills in the "
                    "directory, and it is the directory, not the cabling, "
                    "that a server will have to ask in order to find its "
                    "storage."
                ),
                plain=(
                    "Each port logs in to the name server, the fabric's "
                    "directory, and registers its WWNs, its address and the "
                    "protocol it speaks: SCSI over Fibre Channel here, "
                    "where it could be NVMe over Fibre Channel or, for a "
                    "mainframe, FICON. Hosts register as initiators, array "
                    "ports as targets. Five entries, and no queries yet."
                ),
                standard=(
                    "Each port logs in to the name server at the well-known "
                    "address FFFFFC and registers its port and node WWNs, "
                    "its address, and the upper-layer protocol it speaks: "
                    "SCSI over Fibre Channel in this trace, where it could "
                    "equally be NVMe over Fibre Channel or, for a "
                    "mainframe, FICON. Hosts register as initiators and "
                    "array ports as targets. The directory now has five "
                    "entries. No host has asked it anything yet, and what "
                    "it will answer depends on who is asking."
                ),
                technical=(
                    "PLOGI to FFFFFC, then registration of port and node "
                    "names, FC-4 type and features (initiator or target). "
                    "Five name-server entries. No queries yet."
                ),
                expert="NS registration x5 at FFFFFC (FC-4 types, features).",
            ),
            active_regions=[CHASSIS, *DEVICES, *PORT_BLADES, "cp-active", "svc-nameserver"],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=0, port_logins=0,
            elapsed_seconds=630,
            cycle_cost=2,
            **_QUIET,
        ),
        FabricState(
            step=5,
            phase="zoning",
            label="Zoning: each host is told only about its own targets",
            description=L(
                novice=(
                    "Each server now asks the directory a question: what "
                    "storage is out there? The answer is not the whole "
                    "list. An administrator has already written zones, "
                    "using the management tool in the corner of the map. A "
                    "zone is a short list of devices that are allowed to "
                    "talk to each other. There are three. The database "
                    "server is in a zone with one array. The virtualization "
                    "server and the test server are each in a zone with the "
                    "other array. So each server is told about exactly one "
                    "storage port, the one in its own zone, and the other "
                    "port is simply left out of the answer. A server cannot "
                    "even see storage it has not been given."
                ),
                plain=(
                    "Each host asks the name server which targets exist, "
                    "and the answer is filtered by zone. Three zones, "
                    "written beforehand in SANnav, are in force: "
                    "db_powermax (database host, PowerMax port), "
                    "vm_powerstore (virtualization host, PowerStore port) "
                    "and test_powerstore (test host, PowerStore port). "
                    "Each host is told about one target. The same zone set "
                    "is compiled into filters in the port-blade hardware, "
                    "so the rule applies to frames as well as to lookups."
                ),
                standard=(
                    "Each host queries the name server for targets, and the "
                    "answer is filtered by zone. A zone is a named group of "
                    "ports that may talk to one another; the three in force "
                    "were written beforehand in SANnav and each pairs one "
                    "host with one array port: db_powermax, vm_powerstore "
                    "and test_powerstore. Each host therefore learns of "
                    "exactly one target; the other is not refused, it is "
                    "absent from the reply. The same zone set is compiled "
                    "into filters in the port-blade hardware, so the rule "
                    "does not depend on a host believing the directory."
                ),
                technical=(
                    "Name-server queries return zone-filtered results: "
                    "three single-initiator zones (WWN members), one target "
                    "visible per host. The effective zone set is pushed to "
                    "the port-blade ASICs for frame-level enforcement. "
                    "SANnav is the configuration source, not a path "
                    "element."
                ),
                expert="Zone-filtered NS replies; 3 single-initiator zones; hard zoning programmed.",
            ),
            active_regions=[
                CHASSIS, *HOSTS, *PORT_BLADES, "cp-active",
                "svc-nameserver", "svc-zoning", MANAGER,
            ],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=n_zones, port_logins=0,
            elapsed_seconds=640,
            cycle_cost=3,
            **_QUIET,
        ),
        FabricState(
            step=6,
            phase="plogi",
            label="Port login: each host opens a session with its target",
            description=L(
                novice=(
                    "Each server now knows the address of its storage, and "
                    "it logs in again, this time to the storage port "
                    "itself. This is called a port login. The two ends "
                    "tell each other what they can handle and agree to hold "
                    "a conversation. For the first time something travels "
                    "the whole way across the director: in at a port blade "
                    "on the server side, over one of the two core blades in "
                    "the middle, and out at a port blade on the storage "
                    "side. The parts in the top row that handed out "
                    "addresses and answered the directory question have "
                    "gone dark. They gave permission, and they are not "
                    "needed to carry the conversation."
                ),
                plain=(
                    "Each host sends port login (PLOGI) to the one target "
                    "it was told about, then a process login that sets up "
                    "the storage protocol itself. Three sessions open. "
                    "These are the first frames to cross the director end "
                    "to end: port blade, core routing blade, port blade. "
                    "The control processor and the fabric services are no "
                    "longer involved."
                ),
                standard=(
                    "Each host sends port login (PLOGI) to the target the "
                    "name server named, and the two ports exchange their "
                    "parameters; a process login (PRLI) then establishes "
                    "the SCSI session on top. Three sessions open, one per "
                    "zone. These are the first frames to cross the "
                    "director device to device: in at the host-side port "
                    "blade, across a core routing blade, out at the "
                    "storage-side port blade. From here on the control "
                    "processor and the fabric services are dark, because "
                    "they grant permission and switch nothing."
                ),
                technical=(
                    "PLOGI then PRLI (FCP) from each initiator to its one "
                    "visible target: three sessions. First device-to-device "
                    "frames traverse port blade, CR blade, port blade. "
                    "Control plane idle on the data path."
                ),
                expert="PLOGI/PRLI x3. Data path: PB, CR, PB. Control plane out.",
            ),
            active_regions=[CHASSIS, *DEVICES, *DATA_PATH],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=n_zones, port_logins=n_sessions,
            elapsed_seconds=650,
            cycle_cost=2,
            **_QUIET,
        ),
        FabricState(
            step=7,
            phase="io",
            label="I/O flows, one credit per frame",
            description=L(
                novice=(
                    "Data is moving. The servers read and write, and every "
                    "piece of data, every frame, uses up one credit when it "
                    "is sent. When the far end has taken the frame and "
                    "freed the space, it sends a tiny signal back and the "
                    "credit returns. A sender with no credits simply waits. "
                    "This is why a Fibre Channel network does not lose "
                    "data when it gets busy: nothing is ever sent unless "
                    "there is already room for it. The fast AI networks "
                    "elsewhere in this collection that use InfiniBand "
                    "follow the same rule. The rates shown are examples, "
                    "not measurements."
                ),
                plain=(
                    "I/O flows on all three sessions. Every frame spends a "
                    "buffer-to-buffer credit, and the receiver hands the "
                    "credit back when it has freed the buffer. A port with "
                    "no credit waits; it does not send and hope. That is "
                    "why the fabric does not drop frames under load, and it "
                    "is the same rule as the InfiniBand fabric in the "
                    "Quantum-X800 twin. Rates are illustrative: 40, 30 and "
                    "10 Gb/s."
                ),
                standard=(
                    "I/O flows on all three sessions. Every frame spends "
                    "one buffer-to-buffer credit on each link it crosses, "
                    "and the receiver returns the credit, with a signal "
                    "called R_RDY, once it has freed the buffer. A port "
                    "with no credit waits. Frames are therefore never sent "
                    "into a full buffer and the fabric does not drop them "
                    "under load: lossless by construction, the same rule "
                    "as the InfiniBand fabric in the Quantum-X800 twin, "
                    "and the opposite default from Ethernet. Rates are "
                    "illustrative (40, 30 and 10 Gb/s); Dell quotes 24,000 "
                    "frame buffers per switching chip."
                ),
                technical=(
                    "Class 3 I/O on three sessions; BB credit decremented "
                    "per frame, restored by R_RDY. 80 Gb/s total "
                    "(illustrative). Sent without credit: 0 by "
                    "construction. 24,000 frame buffers per ASIC (Dell)."
                ),
                expert="Class 3 under BB credit, R_RDY return. 80 Gb/s illustrative.",
            ),
            active_regions=[CHASSIS, *DEVICES, *DATA_PATH],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=n_zones, port_logins=n_sessions,
            elapsed_seconds=700,
            cycle_cost=2,
            **_traffic(),
        ),
        FabricState(
            step=8,
            phase="probe",
            label="A frame aimed outside its zone goes nowhere",
            description=L(
                novice=(
                    "Now the rule is put to the test. The test server is a "
                    "proper member of this network. It is cabled, it logged "
                    "in, it has an address, and it is allowed to use one "
                    "array. It now tries to open a conversation with the "
                    "other array, the one that belongs to the database. "
                    "Nobody told it that array's address, but addresses "
                    "are not secret and can be guessed. The director's "
                    "hardware checks the frame against the zones, finds "
                    "that sender and destination share none, and throws it "
                    "away. Look at the two counters. Frames delivered "
                    "outside a zone is zero, and frames discarded by zoning "
                    "is one. The zero means something because an attempt "
                    "was really made. Meanwhile the three permitted "
                    "conversations carry on untouched."
                ),
                plain=(
                    "The test. The test host is inside the fabric by any "
                    "ordinary measure: cabled, logged in, registered, and "
                    "zoned to the PowerStore port. It sends a port login to "
                    "the PowerMax port, which it shares no zone with. The "
                    "name server never gave it that address, but addresses "
                    "can be guessed. Port-blade hardware checks the frame "
                    "against the zone filters and discards it. Frames "
                    "delivered outside a zone: 0. Frames discarded by "
                    "zoning: 1. The three zoned flows are unaffected."
                ),
                standard=(
                    "The rule, tested. The test host is inside the fabric "
                    "by every ordinary measure: cabled, logged in, "
                    "registered, and zoned to the PowerStore port. It "
                    "sends a port login to the PowerMax port, with which "
                    "it shares no zone. The name server never told it that "
                    "address, but Fibre Channel addresses can be guessed, "
                    "which is why the directory's silence is not the "
                    "control. Port-blade hardware checks the frame against "
                    "the compiled zone set and discards it. Frames "
                    "delivered outside a zone stays at 0 while frames "
                    "discarded by zoning moves to 1, so the zero is a "
                    "tested zero. The three zoned flows do not notice. "
                    "Which blade's chip performs the check is a platform "
                    "detail this twin does not assert."
                ),
                technical=(
                    "host-h3 (FLOGI done, zoned to stor-s2 only) sends "
                    "PLOGI to stor-s1's FCID. No common zone: discarded by "
                    "hardware zone enforcement, never delivered. Outside "
                    "zone 0, zoning discards 1; zoned flows unchanged at "
                    "80 Gb/s. Enforcement point (ingress or egress ASIC) "
                    "not asserted."
                ),
                expert="Out-of-zone PLOGI h3 to s1: discarded. Delivered outside zone 0.",
            ),
            active_regions=[CHASSIS, *DEVICES, *DATA_PATH],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=n_zones, port_logins=n_sessions,
            blocked_path=[PROBE[0], PROBE[1]],
            elapsed_seconds=760,
            cycle_cost=3,
            **probe,
        ),
        FabricState(
            step=9,
            phase="slowdrain",
            label="Slow drain: one host stops returning credits, a neighbour waits",
            description=L(
                novice=(
                    "Here is what the credit rule costs. The test server "
                    "becomes slow at taking in the data it asked for, so "
                    "it is slow to hand credits back. Frames meant for it "
                    "pile up inside the director. Those frames came from "
                    "the PowerStore array through one port, and the same "
                    "port also serves the virtualization server. Once the "
                    "waiting frames fill the space behind that port, the "
                    "director stops giving the array credits, and the array "
                    "cannot send to anyone, including the virtualization "
                    "server, which has done nothing wrong. It now spends "
                    "most of each second waiting. Nothing has been lost, "
                    "and nothing was sent without a credit. But waiting has "
                    "spread from one slow device to its neighbour. The "
                    "database server uses a different array port and is "
                    "not affected at all."
                ),
                plain=(
                    "The honest cost of credits. The test host starts "
                    "draining slowly, taking frames more slowly than they "
                    "arrive and returning credits late. Frames bound for "
                    "it back up inside the director and consume the "
                    "buffers behind the PowerStore port, which the "
                    "virtualization host shares. The director withholds "
                    "credits from the array, so the innocent flow stalls "
                    "too: 700 ms of every second waiting, 30 Gb/s down to "
                    "9 (illustrative). No frame was sent without a credit. "
                    "The database host, on a different array port, keeps "
                    "its 40 Gb/s."
                ),
                standard=(
                    "The honest cost of never sending without a credit. "
                    "The test host becomes a slow-drain device: it takes "
                    "frames more slowly than they arrive, so it returns "
                    "credits late. Frames bound for it wait inside the "
                    "director and occupy the buffers behind the PowerStore "
                    "port. The director then has fewer credits to give the "
                    "array, and the array cannot send to the "
                    "virtualization host either, because both hosts share "
                    "that one port. The innocent flow waits 700 ms of "
                    "every second and falls from 30 Gb/s to 9 "
                    "(illustrative). Frames sent without a credit is still "
                    "0, and the database host, on another array port, "
                    "holds 40 Gb/s. In a worse case than this one, a "
                    "switch that has held a frame past its hold time "
                    "discards it, which is the one way a Fibre Channel "
                    "fabric loses frames on purpose."
                ),
                technical=(
                    "host-h3 slow-drains (late R_RDY): frames for it hold "
                    "buffers, back-pressure reaches the shared target "
                    "F_Port, credits to stor-s2 dry up. Victim h2>s2: "
                    "700,000 µs/s stalled, 30 to 9 Gb/s; h3>s2 at 1 Gb/s; "
                    "h1>s1 unchanged. No credit violations. Frames held "
                    "past hold time would be discarded (not modelled)."
                ),
                expert="Slow drain at h3: back-pressure to shared s2 port. Victim 30 to 9 Gb/s.",
            ),
            active_regions=[CHASSIS, *DEVICES, *DATA_PATH],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=n_zones, port_logins=n_sessions,
            stalled_regions=[SLOW_DEVICE, VICTIM[0], VICTIM[1]],
            elapsed_seconds=820,
            cycle_cost=3,
            **_traffic(slow=True, discarded_before=carried),
        ),
        FabricState(
            step=10,
            phase="quarantine",
            label="Quarantine: the slow flow is moved aside",
            description=L(
                novice=(
                    "The director notices. Its monitoring software sees a "
                    "port that keeps running out of credits and marks the "
                    "test server as the cause. The traffic headed for that "
                    "server is then moved into a separate low-priority "
                    "lane with its own credits, so the frames waiting for "
                    "it no longer use up the space everything else needs. "
                    "The virtualization server gets its full speed back. "
                    "The test server is still slow, because the fault is "
                    "in that server and the network cannot repair it; all "
                    "the network can do is stop it from holding up others. "
                    "An alert goes to the management tool for a person to "
                    "follow up. The speeds shown are examples."
                ),
                plain=(
                    "Fabric OS's monitoring flags the port that keeps "
                    "running out of credit, and slow-drain device "
                    "quarantine moves traffic bound for the test host onto "
                    "a low-priority virtual channel with credits of its "
                    "own. Frames waiting for the slow device stop using "
                    "the buffers other flows need, and the virtualization "
                    "host returns to 30 Gb/s. The test host stays at 1 "
                    "Gb/s: the fault is in the device and the fabric can "
                    "only contain it. Rates are illustrative."
                ),
                standard=(
                    "Fabric Performance Impact monitoring, part of Fabric "
                    "OS, flags the port that keeps running out of credit, "
                    "and slow-drain device quarantine (a Broadcom Fabric "
                    "OS feature) moves traffic bound for the test host "
                    "onto a low-priority virtual channel, a subdivision of "
                    "a link with its own credits. Frames waiting for the "
                    "slow device no longer occupy the buffers other flows "
                    "need: the victim's stall falls to 0 and it returns to "
                    "30 Gb/s. The slow host stays at 1 Gb/s, because the "
                    "fault is in the device and the fabric can only "
                    "contain it. How completely quarantine relieves a "
                    "shared array port depends on the traffic; the full "
                    "recovery drawn here is illustrative and is this "
                    "twin's reading."
                ),
                technical=(
                    "FPI flags the credit-starved F_Port; slow-drain "
                    "device quarantine moves flows destined to host-h3 to "
                    "a low-priority VC. Victim stall 0, h2>s2 back to 30 "
                    "Gb/s; h3>s2 remains 1 Gb/s. Recovery magnitude "
                    "illustrative."
                ),
                expert="FPI flags, quarantine to low-priority VC. Victim recovers; h3 stays slow.",
            ),
            active_regions=[CHASSIS, *DEVICES, *DATA_PATH],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=n_zones, port_logins=n_sessions,
            stalled_regions=[SLOW_DEVICE],
            elapsed_seconds=900,
            cycle_cost=2,
            **_traffic(slow=True, quarantined=True, discarded_before=carried),
        ),
        FabricState(
            step=11,
            phase="steady",
            label="Steady: zoned pairs only, a credit behind every frame",
            description=L(
                novice=(
                    "The network settles. Three conversations are running, "
                    "each between a server and the one array it was zoned "
                    "with, and every frame in them was sent against a "
                    "credit. The single frame that tried to cross a zone "
                    "boundary is still the only one ever discarded, and "
                    "none was ever delivered where it should not have "
                    "been. The slow server remains set aside until someone "
                    "fixes it. A real storage network would be two "
                    "separate copies of everything drawn here, called "
                    "fabric A and fabric B, with every server and array "
                    "connected to both, so that one whole director can "
                    "fail without any server losing its storage."
                ),
                plain=(
                    "Steady state: three sessions, each inside a zone, "
                    "every frame sent against a credit. Frames delivered "
                    "outside a zone is still 0 and the one probe frame is "
                    "still the only discard. The slow host stays "
                    "quarantined until it is repaired. A production SAN "
                    "builds this twice, as independent fabrics A and B, "
                    "with every host and array attached to both."
                ),
                standard=(
                    "Steady state. Three sessions carry I/O, each between "
                    "a host and the one target it shares a zone with, and "
                    "every frame was sent against a credit. Frames "
                    "delivered outside a zone is 0, as it has been on "
                    "every step, and the probe frame remains the only "
                    "discard. The slow host stays quarantined until "
                    "someone repairs it. One fabric is drawn; a production "
                    "storage network builds two that share nothing, A and "
                    "B, and attaches every host and array to both, so a "
                    "whole director can be lost without losing a path."
                ),
                technical=(
                    "Steady: three zoned sessions, 71 Gb/s (illustrative), "
                    "outside zone 0, zoning discards 1 (cumulative), "
                    "credit violations 0, victim stall 0. host-h3 remains "
                    "quarantined. Production practice: dual air-gapped "
                    "fabrics with multipathing."
                ),
                expert="Steady. 3 zoned sessions, 0 outside zone, 0 without credit.",
            ),
            active_regions=[CHASSIS, *DEVICES, *DATA_PATH],
            devices_logged_in=len(DEVICES), names_registered=len(DEVICES),
            zones_active=n_zones, port_logins=n_sessions,
            stalled_regions=[SLOW_DEVICE],
            elapsed_seconds=1200,
            cycle_cost=1,
            **_traffic(slow=True, quarantined=True, discarded_before=carried),
        ),
    ]
