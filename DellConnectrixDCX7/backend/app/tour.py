"""The narrated tour of the Connectrix ED-DCX7 director — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on a fabric that is cabled and silent, follow a host through fabric
login, the name server and zoning, cross the director with the first I/O, and
then watch the rule tested. The frontend player owns the clock; nothing here
knows about time, IO or the web (AST-checked in ``tests/test_tour.py``, the
same rule as ``engine.py``).

The signature beat is ``nothing-outside-the-zone``: a host that is logged in,
registered and zoned elsewhere aims a frame at a target outside its zones, and
the frame is discarded while the counter of frames delivered outside a zone
stays at zero. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat is
the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``FabricAnatomy`` is unchanged:

    0  what stands outside the switching: hosts, array ports, SANnav, power
    1  the control plane: control processors and the fabric services
    2  the data path: port blades and core routing blades

The order is deliberate. Peeling to layer 2 for the traffic beats ghosts the
control plane, which is the lesson: it granted permission and carries no I/O.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from twinkit.glossary import term

from .leveling import L
from .models import FabricAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "nothing-outside-the-zone"

_OUTSIDE = 0
_CONTROL = 1
_DATA = 2

_CONTROL_KINDS = {"control", "service"}
_DATA_KINDS = {"portblade", "core"}

_HOSTS = ["host-h1", "host-h2", "host-h3"]
_TARGETS = ["stor-s1", "stor-s2"]
_BLADES = ["blade-hosts", "blade-storage"]
_CORES = ["core-c1", "core-c2"]
_SERVICES = ["svc-login", "svc-nameserver", "svc-zoning"]


def layer_map(anatomy: FabricAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""

    def layer(kind: str) -> int:
        if kind in _DATA_KINDS:
            return _DATA
        if kind in _CONTROL_KINDS:
            return _CONTROL
        return _OUTSIDE

    return {r.id: layer(r.kind) for r in anatomy.regions}


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "fc-sfp-transceiver": ("blade-hosts", "blade-storage"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="fc-sfp-transceiver",
            url="/photos/fc-sfp-transceiver-1600.webp",
            caption="A generic Fibre Channel SFP+ optical transceiver (a QLogic-branded 16 Gb/s part, not Dell's). Every port on a director's port blade takes a module like this one, and the fibre plugs into the module.",
            credit="Antonio Kless · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: FabricAnatomy) -> Tour:
    """The ED-DCX7 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    data_row = frame(*_HOSTS, *_BLADES, *_CORES, *_TARGETS)

    steps = [
        TourStep(
            id="cabled-is-not-connected",
            title="Cabled is not connected",
            script=L(
                novice=(
                    "This is a storage network. On the left are three "
                    "servers. On the right are connections to two storage "
                    "arrays, the machines that hold the servers' data. In "
                    "the middle is a director, a large and very reliable "
                    "switch made for exactly this job, here a Dell "
                    "Connectrix ED-DCX7. Every cable is already plugged in. "
                    "On a simple network that would be most of the work. "
                    "Here it is none of it. By the end of this tour you "
                    "will have seen the four things a server must do "
                    "before it may send its storage a single piece of data."
                ),
                standard=(
                    "A storage network, cabled and dark. Three hosts on the "
                    "left, two array ports on the right, and between them "
                    "one Connectrix ED-DCX7-8B, Dell's 64 Gb/s Fibre "
                    "Channel director, built by Broadcom as the Brocade X7. "
                    "The row above the data path is the control plane: two "
                    "control processors and the fabric services they run. "
                    "Every cable is in, and in Fibre Channel that grants "
                    "nothing. A device must log in before it can speak, and "
                    "may speak only to what it was zoned with."
                ),
                expert=(
                    "ED-DCX7-8B, three initiators, two targets, cabled, "
                    "dark. No FCIDs."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-director-wakes",
            photo_id="fc-sfp-transceiver",
            title="The director boots and tests itself",
            script=L(
                novice=(
                    "Power on. The director is a chassis that holds cards "
                    "called blades. The two wide ones at the top are "
                    "control blades. They run its operating system, Fabric "
                    "OS; one is in charge and the other waits to take over "
                    "if it fails. The tall ones at the sides are port "
                    "blades, with 48 sockets each for servers and storage. "
                    "The two in the middle are core blades, which carry "
                    "traffic from one port blade to another. Before any of "
                    "them is allowed to carry anything, each one tests "
                    "itself. This takes minutes, and it is the longest wait "
                    "in the whole story."
                ),
                standard=(
                    "Power on. Both control processors boot Fabric OS and "
                    "settle into active and standby. The port blades, 48 "
                    "ports of 64 Gb/s each, and the two core routing blades "
                    "that join them run power-on self-test before any port "
                    "is enabled. It is the longest stage in the trace, and "
                    "it is paid before a single device is heard. The saved "
                    "zone configuration loads with it, with default zoning "
                    "set to no access."
                ),
                expert=(
                    "FOS boot, CP HA sync, blade POST: longest stage. "
                    "Default zone no access."
                ),
            ),
            camera=frame(*_SERVICES, *_BLADES, "power-cooling"),
            region_ids=["power-cooling", "cp-active", "cp-standby", *_BLADES, *_CORES],
            layer_reveal=_CONTROL,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="fabric-login",
            title="First words: a login to the fabric itself",
            script=L(
                novice=(
                    "The links have come up, and each device now speaks for "
                    "the first time. It does not speak to another device. "
                    "It speaks to the network, asking to join. This is "
                    "called a fabric login. The device gives its World Wide "
                    "Name, a permanent identifier built into its adapter. "
                    "The director replies with an address to use, and with "
                    "a number of credits. A credit is permission to send "
                    "one piece of data, and it stands for one free space "
                    "waiting at the other end of the cable. All five "
                    "devices now have an address. None of them knows the "
                    "others exist."
                ),
                standard=(
                    "With the links up, each port's first frame goes to the "
                    "fabric itself: fabric login, FLOGI, sent to the login "
                    "server at the well-known address FFFFFE. It carries "
                    "the port's World Wide Name. The reply assigns a 24-bit "
                    "address and exchanges buffer-to-buffer credit, the "
                    "count of frames each end may have outstanding on the "
                    "link. Five ports are logged in. They have addresses "
                    "and credits and no knowledge of one another."
                ),
                expert="FLOGI x5 to FFFFFE: FCID and BB_Credit. No peers known.",
            ),
            camera=frame(*_HOSTS, *_SERVICES, "blade-storage", pad=1.5),
            region_ids=[*_HOSTS, *_TARGETS, *_BLADES, "cp-active", "svc-login"],
            layer_reveal=_CONTROL,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="told-only-about-its-own",
            title="The directory answers according to who is asking",
            script=L(
                novice=(
                    "Every device has now signed in to the network's "
                    "directory, the name server. Each server asks it a "
                    "question: what storage is out there? The answer "
                    "depends on who is asking. An administrator has written "
                    "zones, using the management tool at the top right. A "
                    "zone is a short list of devices that may talk to each "
                    "other. The database server is zoned with one array. "
                    "The other two servers are each zoned with the other "
                    "array. So each server hears about exactly one storage "
                    "port. The other is not refused. It is simply missing "
                    "from the answer."
                ),
                standard=(
                    "Each port has registered with the name server, the "
                    "fabric's directory, and each host now asks it which "
                    "targets exist. The answer is filtered by zone. A zone is "
                    + term("zone", "a named group of ports that may talk to one another")
                    + "; three are in force, written beforehand in SANnav, "
                      "each pairing one host with one array port. Every host "
                      "learns of exactly one target. The same zone set is "
                      "compiled into filters in the port-blade hardware, so "
                      "the rule will hold for frames as well as for lookups."
                ),
                expert=(
                    "NS registration, then zone-filtered queries: one "
                    "target per host. Hard zoning programmed."
                ),
            ),
            camera=frame(*_HOSTS, *_SERVICES, "sannav", pad=1.5),
            region_ids=[
                *_HOSTS, *_BLADES, "cp-active", "svc-nameserver", "svc-zoning", "sannav",
            ],
            layer_reveal=_CONTROL,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="port-login-crosses-the-core",
            title="Across the director, and the control plane steps aside",
            script=L(
                novice=(
                    "Now each server logs in once more, this time to its "
                    "storage port directly. This is a port login, and it "
                    "opens the conversation the server wanted all along. "
                    "Follow the path. In at the port blade on the left, "
                    "across one of the two core blades in the middle, out "
                    "at the port blade on the right. The row at the top "
                    "has faded. Those parts handed out addresses and "
                    "answered the directory question. They gave "
                    "permission, and they are not in the path the data "
                    "takes."
                ),
                standard=(
                    "Each host sends port login, PLOGI, to the one target "
                    "it was told about, and a process login sets up the "
                    "storage protocol on top. Three sessions open, one per "
                    "zone. These are the first frames to cross the "
                    "director device to device: host-side port blade, a "
                    "core routing blade, storage-side port blade. The "
                    "control processors and fabric services have faded "
                    "from the picture because they are not on that path. "
                    "They grant permission and switch nothing."
                ),
                expert="PLOGI/PRLI x3 over PB, CR, PB. Control plane off the path.",
            ),
            camera=data_row,
            region_ids=[*_HOSTS, *_BLADES, *_CORES, *_TARGETS],
            layer_reveal=_DATA,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-credit-per-frame",
            title="Data moves, one credit at a time",
            script=L(
                novice=(
                    "Data is flowing. Every piece of it, called a frame, "
                    "uses up one credit when it is sent. When the other "
                    "end has taken the frame and made room again, it sends "
                    "a small signal back and the credit returns. A sender "
                    "with no credits waits. It never sends and hopes for "
                    "the best. That is why this kind of network does not "
                    "lose data when it gets busy: nothing is sent unless "
                    "there is already somewhere for it to land. The "
                    "InfiniBand network elsewhere in this collection "
                    "works by the same rule."
                ),
                standard=(
                    "I/O flows on all three sessions. Every frame spends a "
                    "buffer-to-buffer credit on each link it crosses, and "
                    "the receiver returns the credit once it has freed the "
                    "buffer. A port with no credit waits. Nothing is ever "
                    "sent into a full buffer, so the fabric does not drop "
                    "frames under load. It is lossless by construction, "
                    "the same rule as the InfiniBand fabric in the "
                    "Quantum-X800 twin. The rates on screen are "
                    "illustrative."
                ),
                expert="Class 3 under BB credit, R_RDY return. Lossless by construction.",
            ),
            camera=data_row,
            region_ids=[*_HOSTS, *_BLADES, *_CORES, *_TARGETS],
            layer_reveal=_DATA,
            trace_cursor=7,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The test server has joined the network properly and "
                        "has permission to use the PowerStore storage port. "
                        "Now it guesses the address of the PowerMax port, "
                        "which it has no permission to use, and sends one "
                        "login message straight to it. Two counters are on "
                        "screen: messages delivered outside a zone, and "
                        "messages thrown away by zoning. What do you expect "
                        "them to read afterwards?"
                    ),
                    standard=(
                        "The test host is logged in, registered and zoned to "
                        "the PowerStore port. It guesses the PowerMax port's "
                        "address and sends one port login to it, a port it "
                        "shares no zone with. What do the two counters, frames "
                        "delivered outside a zone and frames discarded by "
                        "zoning, read afterwards?"
                    ),
                    expert=(
                        "A logged-in host sends one PLOGI to a guessed FCID "
                        "outside its zones. Delivered outside a zone, and "
                        "discarded by zoning: what do they read?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Delivered outside a zone goes up to one. The "
                            "directory only hid the PowerMax port from the "
                            "test server, and a guessed address gets round a "
                            "hidden listing."
                        ),
                        standard=(
                            "Delivered outside a zone moves to 1: the name "
                            "server only hid the address, and a guessed "
                            "address still gets through."
                        ),
                        expert=(
                            "Delivered 1: zoning only filters the name server."
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Delivered outside a zone stays at zero, and "
                            "thrown away by zoning goes up to one. The message "
                            "is checked against the zones on its way and "
                            "dropped."
                        ),
                        standard=(
                            "Delivered outside a zone stays at 0 and discarded "
                            "by zoning moves to 1."
                        ),
                        expert=(
                            "Delivered 0, discarded by zoning 1."
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Both stay at zero. The test server was never told "
                            "the PowerMax port's address, so its message "
                            "cannot even leave the server."
                        ),
                        standard=(
                            "Both stay at 0: with no address from the name "
                            "server, the frame never leaves the host."
                        ),
                        expert=(
                            "Both 0: no name-server answer, no frame sent."
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The directory never told the test server that "
                        "address, but addresses can be guessed, so the "
                        "directory keeping quiet is not what protects the "
                        "PowerMax port. The list of zones is also built into "
                        "filters in the port blades' chips. Port-blade "
                        "hardware checks the frame against the zone set and "
                        "discards it, so the message is counted as discarded "
                        "by zoning and nothing is delivered outside a zone. "
                        "The zero has now been tested."
                    ),
                    standard=(
                        "Addresses can be guessed, so the directory's silence "
                        "is not the control. Port-blade hardware checks the "
                        "frame against the compiled zone set and discards it. "
                        "Frames delivered outside a zone stays at 0 while "
                        "frames discarded by zoning moves to 1, so the zero is "
                        "a tested zero."
                    ),
                    expert=(
                        "FCIDs can be guessed; name-server filtering is not "
                        "the control. Port-blade hardware checks the frame "
                        "against the zone set and discards it: 0 delivered, 1 "
                        "discarded."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A frame aimed outside its zone goes nowhere",
            script=L(
                novice=(
                    "This is the idea the whole network is built on, put "
                    "to the test. The test server, at the bottom left, is "
                    "a proper member of this network. It is cabled, it "
                    "logged in, it has an address, and it is allowed to "
                    "use one array. Now it tries to start a conversation "
                    "with the other array, the one at the top right that "
                    "belongs to the database. The director's hardware "
                    "checks the frame against the zones, finds that the "
                    "two share none, and throws it away. Frames delivered "
                    "outside a zone: zero. Frames discarded by zoning: "
                    "one. The zero means something, because an attempt "
                    "was really made."
                ),
                standard=(
                    "The rule, tested. The test host is inside the fabric "
                    "by every ordinary measure: cabled, logged in, "
                    "registered, zoned to the PowerStore port. It sends a "
                    "port login to the PowerMax port, with which it shares "
                    "no zone. The name server never told it that address, "
                    "but addresses can be guessed, so the directory's "
                    "silence is not the control. Port-blade hardware "
                    "checks the frame against the zone set and discards "
                    "it. Frames delivered outside a zone stays at zero, "
                    "and frames discarded by zoning moves to one. A device "
                    "may speak only to what it was zoned with."
                ),
                expert=(
                    "Out-of-zone PLOGI, h3 to s1: discarded in hardware. "
                    "Delivered outside zone: 0."
                ),
            ),
            camera=data_row,
            region_ids=["host-h3", "stor-s1", *_BLADES, *_CORES],
            layer_reveal=_DATA,
            trace_cursor=8,
            duration_ms=32_000,
        ),
        TourStep(
            id="slow-drain",
            title="The price of credits: a slow device makes a neighbour wait",
            script=L(
                novice=(
                    "Here is what the credit rule costs. The test server "
                    "becomes slow at taking in data, so it is slow to give "
                    "credits back. Frames meant for it pile up inside the "
                    "director. They came from the lower array through one "
                    "port, and the virtualization server shares that port. "
                    "Once the waiting frames fill the space behind it, the "
                    "array cannot send to either server. The "
                    "virtualization server has done nothing wrong, and it "
                    "now spends most of each second waiting. Nothing was "
                    "lost. The database server, on the other array, never "
                    "notices. Then the director moves the slow server's "
                    "traffic into a lane of its own, and the neighbour "
                    "recovers."
                ),
                standard=(
                    "The honest cost. The test host becomes a slow-drain "
                    "device: it takes frames more slowly than they arrive "
                    "and returns credits late. Frames bound for it occupy "
                    "the buffers behind the PowerStore port, which the "
                    "virtualization host shares, so that innocent flow "
                    "stalls too: 30 gigabits a second down to 9, "
                    "illustrative. Nothing was sent without a credit and "
                    "the database host, on another array port, is "
                    "untouched. On the next step Fabric OS flags the port "
                    "and quarantines the slow flow onto a low-priority "
                    "virtual channel, and the victim recovers."
                ),
                expert=(
                    "Slow drain at h3 back-pressures the shared s2 port: "
                    "victim 30 to 9 Gb/s. Quarantine follows."
                ),
            ),
            camera=frame("host-h2", "host-h3", *_BLADES, "stor-s2", pad=1.5),
            region_ids=["host-h2", "host-h3", "stor-s2", *_BLADES, *_CORES],
            layer_reveal=_DATA,
            trace_cursor=9,
            duration_ms=32_000,
        ),
        TourStep(
            id="zoned-and-credited",
            title="Steady: every frame inside a zone and behind a credit",
            script=L(
                novice=(
                    "The whole network again, settled. Three conversations "
                    "are running, each between a server and the one array "
                    "it was zoned with, and every frame was sent against a "
                    "credit. The slow server is still set aside until "
                    "someone fixes it. Remember the order: link, fabric "
                    "login, name server, zone, port login, and only then "
                    "data. One more thing a real site would do is build "
                    "all of this twice, as two separate networks that "
                    "share nothing, with every server and array connected "
                    "to both. Then a whole director can fail and no server "
                    "loses its storage."
                ),
                standard=(
                    "Steady state. Three sessions, each inside a zone, "
                    "every frame sent against a credit; frames delivered "
                    "outside a zone has been zero on every step. The slow "
                    "host stays quarantined until it is repaired. One "
                    "fabric is drawn here. A production storage network "
                    "builds two that share nothing, fabric A and fabric B, "
                    "and attaches every host and array to both. The "
                    "arrays behind these ports are the PowerMax and "
                    "PowerStore twins in this repo."
                ),
                expert="Steady: 3 zoned sessions, 0 outside zone, 0 without credit. Build it twice (A/B).",
            ),
            camera=whole_map(anatomy),
            region_ids=[*_HOSTS, *_BLADES, *_CORES, *_TARGETS],
            layer_reveal=_OUTSIDE,
            trace_cursor=11,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="dcx7-tour",
        title="Log in before you speak",
        intro=L(
            novice=(
                "A guided walk through how a server earns the right to "
                "reach its storage, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk from a cabled, silent fabric to zoned I/O "
                "under credits. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated FLOGI-to-I/O walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: FabricAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
