"""The narrated tour of a two-fabric SAN on Connectrix DS-7710B switches — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
from two dark switches kept apart, through two paths per host, a port that
is cabled and not licensed, a Ports on Demand kit, and switch A's single
power-and-fan unit failing with no host left without a path (the signature
beat), to the repair. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``).

Layers (region id -> layer):

    0  the boxes: hosts, switches, their power-and-fan units, arrays
    1  what the licence and the design add: Ports on Demand, the absent ISL
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import FabricAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-san-is-redundant"

_BOXES = 0
_DESIGN = 1

_DESIGN_KINDS = {"license", "ghost"}
_SWITCHES = ["switch-a", "switch-b"]
_UNITS = ["unit-a", "unit-b"]
_HOSTS = [f"host-{i}" for i in range(1, 8)]
_FIRST_HOSTS = _HOSTS[:6]
_ARRAYS = ["array-1", "array-2"]


def layer_map(anatomy: FabricAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        r.id: (_DESIGN if r.kind in _DESIGN_KINDS else _BOXES)
        for r in anatomy.regions
    }


def build_tour(anatomy: FabricAnatomy) -> Tour:
    """The DS-7710B tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    switches_frame = frame(*_SWITCHES, *_UNITS, "no-isl", "pod-a", "pod-b")

    steps = [
        TourStep(
            id="two-switches-kept-apart",
            title="Two switches that are never connected",
            script=L(
                novice=(
                    "This is a small storage network for seven servers and "
                    "two storage arrays. In the middle are two Dell "
                    "Connectrix DS-7710B switches. Look at the gap between "
                    "them: nothing joins them, and that is deliberate. "
                    "Every server along the top and every array along the "
                    "bottom has one cable to each switch. Everything is "
                    "switched off. The tour is about why a storage network "
                    "is built as two of everything."
                ),
                standard=(
                    "A small SAN, top to bottom: seven hosts, two DS-7710B "
                    "switches with no link between them, and two arrays. "
                    "Every host and array has one port on each switch. "
                    "Dark. The tour shows why the redundancy lives in the "
                    "design, not in the box."
                ),
                expert="7 hosts, 2 arrays, 2 x DS-7710B, dual fabric, no ISL. Dark.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOXES,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="two-fabrics-boot",
            title="Each switch is a whole network on its own",
            script=L(
                novice=(
                    "Both switches start. Each becomes the whole of its own "
                    "network, A and B, with its own address book and its "
                    "own list of who may talk to whom. Each has one power "
                    "supply and fan unit, according to Dell's page. Keep "
                    "an eye on the one on switch A."
                ),
                standard=(
                    "Both switches boot Fabric OS. With no ISL each forms "
                    "its own fabric with its own name server and zone set. "
                    "Each runs on one integrated power and fan unit (Dell's "
                    "page; its heading says three fans, and redundancy is "
                    "not stated)."
                ),
                expert="Two single-switch fabrics; one integrated PSU/fan unit each (per Dell's page).",
            ),
            camera=frame(*_SWITCHES, *_UNITS),
            region_ids=[*_SWITCHES, *_UNITS],
            layer_reveal=_BOXES,
            trace_cursor=1,
            duration_ms=22_000,
        ),
        TourStep(
            id="two-paths-each",
            title="Six hosts, two paths each",
            script=L(
                novice=(
                    "The servers log in, each network is told who may talk "
                    "to whom, and work starts. Every server reaches its "
                    "storage two ways, once through each switch. Software "
                    "on the server uses both routes and watches them."
                ),
                standard=(
                    "Devices log in to their fabric, each fabric is zoned "
                    "on its own, and I/O runs. Each host sees its LUN on "
                    "two paths, one per fabric, and multipathing uses "
                    "both. Eight devices per switch: the base licence, "
                    "exactly."
                ),
                expert="FLOGI, per-fabric zoning, MPIO on 2 paths. 8 ports used of 8 licensed.",
            ),
            camera=whole_map(anatomy),
            region_ids=[*_SWITCHES, *_FIRST_HOSTS, *_ARRAYS],
            layer_reveal=_BOXES,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="cabled-is-not-licensed",
            title="Port 9: plugged in, and off",
            script=L(
                novice=(
                    "A seventh server arrives and is plugged into socket 9 "
                    "on each switch. Nothing happens. The switch has 24 "
                    "sockets, but its licence switches on only eight, and "
                    "this is the ninth thing plugged in. The cable is in, "
                    "and the port stays dark."
                ),
                standard=(
                    "Host 7 is cabled to port 9 on both switches: the ninth "
                    "device on an eight-port licence. Ports cabled 9, ports "
                    "licensed 8; port 9 stays offline. pod_needed(9) = 1."
                ),
                expert="Port 9 cabled, unlicensed, offline. pod_needed(9) = 1.",
            ),
            camera=frame("host-7", *_SWITCHES, "pod-a", "pod-b"),
            region_ids=[*_SWITCHES, "pod-a", "pod-b", "host-7"],
            layer_reveal=_DESIGN,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-kit-lights-the-port",
            title="One Ports on Demand kit, and port 9 comes up",
            script=L(
                novice=(
                    "A licence kit is entered on each switch. It switches "
                    "on sockets 9 to 16, and the new server's cables come "
                    "to life straight away. Nothing else was touched."
                ),
                standard=(
                    "One Ports on Demand kit per switch enables ports 9-16 "
                    "(Dell: 8 per kit, to 24). Port 9 comes online on both "
                    "fabrics, host 7 logs in, and a zone is added on each."
                ),
                expert="POD kit: ports 9-16; port 9 up, zoned on both fabrics.",
            ),
            camera=switches_frame,
            region_ids=[*_SWITCHES, "pod-a", "pod-b"],
            layer_reveal=_DESIGN,
            trace_cursor=6,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Weeks from now the power and fan unit in switch A "
                        "will fail, and switch A will stop. Seven servers "
                        "are using the storage, each with one cable to each "
                        "switch. How many of them lose their storage?"
                    ),
                    standard=(
                        "Switch A's single power-and-fan unit is about to "
                        "fail, stopping switch A. Seven hosts each have one "
                        "port per fabric. How many are left with no path?"
                    ),
                    expert="Unit A fails; 7 dual-fabric hosts. Hosts with 0 paths?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None. Every server still has its cable to "
                            "switch B, so each keeps one route"
                        ),
                        standard="None: each keeps its fabric-B path",
                        expert="0",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "About half, the ones that happened to be using "
                            "switch A at that moment"
                        ),
                        standard="About half: those whose I/O was on fabric A",
                        expert="~half",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "All seven, because a switch with one power unit "
                            "is a single point of failure for everything"
                        ),
                        standard="All seven: one power unit is a single point of failure",
                        expert="7",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Every server loses the route through switch A and "
                        "keeps the one through switch B. Servers without a "
                        "route: zero. The single power unit is a weak point "
                        "for that one switch, not for the storage network, "
                        "because the network was built as two. With both "
                        "cables in one switch, all seven would be cut off."
                    ),
                    standard=(
                        "Each host loses its fabric-A path and keeps fabric "
                        "B: hosts without a path is 0, computed from the "
                        "ports online. The unit is a single point of failure "
                        "for the switch, not the SAN. With one switch and "
                        "every host dual-cabled to it, all 7 would have none."
                    ),
                    expert="0 pathless; one-switch build 7. SPOF is the switch, not the SAN.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The unit fails, the switch stops, and no host loses its storage",
            script=L(
                novice=(
                    "Switch A's power and fan unit fails, and switch A "
                    "stops. Every server loses one of its two routes. Every "
                    "server still has the other, through switch B. Servers "
                    "without a route: zero. The switch was never the "
                    "redundant part; the network built from two switches "
                    "is. If all the cables had gone into one switch, two "
                    "per server, all seven servers would be cut off now."
                ),
                standard=(
                    "Switch A's power-and-fan unit fails and switch A stops "
                    "(the twin's reading of Dell's \"single integrated power "
                    "and fan unit\"). Every fabric-A path drops; every host "
                    "keeps one path on fabric B. Hosts without a path: 0. "
                    "The switch is not redundant; the SAN is. One switch "
                    "with two cables per host would leave all 7 without a "
                    "path."
                ),
                expert="Switch A down; 7 hosts at 1 path, 0 without. One-switch build: 7 without.",
            ),
            camera=whole_map(anatomy),
            region_ids=["unit-a", "switch-b", *_HOSTS, *_ARRAYS],
            layer_reveal=_DESIGN,
            trace_cursor=8,
            duration_ms=32_000,
        ),
        TourStep(
            id="half-the-paths",
            title="Hours on one fabric",
            script=L(
                novice=(
                    "Each server's software has moved everything onto the "
                    "route through switch B. Work carries on, on half the "
                    "routes, and with no spare: if switch B failed too, "
                    "everything would stop. In real life the switch-over "
                    "takes some seconds of waiting, which this twin does "
                    "not show."
                ),
                standard=(
                    "Multipathing carries every host on its fabric-B path: "
                    "half the paths, no redundancy until switch A returns. "
                    "Failover timers and queueing are not modelled; the "
                    "twin counts paths. The longest stage."
                ),
                expert="N+0 on fabric B; MPIO timers not modelled.",
            ),
            camera=whole_map(anatomy),
            region_ids=["switch-b", *_HOSTS, *_ARRAYS],
            layer_reveal=_DESIGN,
            trace_cursor=9,
            duration_ms=24_000,
        ),
        TourStep(
            id="two-paths-again",
            title="A new unit, and two paths again",
            script=L(
                novice=(
                    "A new power and fan unit goes into switch A, it starts "
                    "up, and every server is back to two routes. No server "
                    "ever lost its storage. Joining the two switches with a "
                    "cable would not have helped: it would have made them "
                    "one network, where a single mistake could reach every "
                    "route at once."
                ),
                standard=(
                    "A replacement unit goes in, switch A boots, devices "
                    "log in again, and every host is back to two paths. "
                    "Hosts without a path was 0 throughout. An ISL between "
                    "the two would survive the same failure but merge the "
                    "fabrics, so one zoning mistake could reach both paths."
                ),
                expert="Unit swapped, fabric A back, 2 paths. ISL would widen a fabric event's reach.",
            ),
            camera=whole_map(anatomy),
            region_ids=[*_SWITCHES, "unit-a", *_HOSTS, *_ARRAYS],
            layer_reveal=_BOXES,
            trace_cursor=10,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="ds7710b-tour",
        title="Two switches, two fabrics, and a port that waits for a licence",
        intro=L(
            novice=(
                "A guided walk through a small storage network: why it uses "
                "two switches that never touch, what a licence kit does, "
                "and what happens when one switch's power unit fails. "
                "Watch, or pause and click anything; the tour waits."
            ),
            standard=(
                "A narrated walk from two dark DS-7710B switches to a "
                "two-fabric SAN, a Ports on Demand kit, and a power-and-fan "
                "unit failure. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated DS-7710B dual-fabric walk-through. Pause to explore.",
        ),
        steps=steps,
        photos=[],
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
