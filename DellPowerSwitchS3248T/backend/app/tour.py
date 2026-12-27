"""The narrated tour of a row managed through one PowerSwitch S3248T-ON —
pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
from the dark switch, through the 48 sockets that fill, the uplinks that
are wider than everything under them, the data fabric failing while every
iDRAC answers (the signature beat), one supply carrying the switch, a
copper port failing, and what was spent. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``).

Every claim the scripts make is one the engine or the anatomy already makes;
the trace index named in each beat is the step whose description says the
same thing. The numbers are read from ``app.budget``.

Layers (region id -> layer):

    0  what the switch serves and depends on: racks, management core, data fabric
    1  the switch itself: its ports, supplies and uplinks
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

from .budget import (
    DEFAULT_RACK,
    FABRIC_GBPS,
    MAX_WATTS,
    PSU_WATTS,
    downlink_gbps,
    endpoints,
    port_sum_gbps,
    ports_spare,
    ports_used,
    psu_load,
    racks_per_switch,
    uplink_gbps,
)
from .leveling import L
from .models import OobAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "reachable-when-the-fabric-is-dark"

_OUTSIDE = 0
_SWITCH = 1
_SWITCH_KINDS = {"switch", "power", "uplink"}

_RACKS = ["rack-1", "rack-2", "rack-3"]
_PER = endpoints()
_N = racks_per_switch()
_USED = ports_used()
_FREE = ports_spare()
_IDRACS = _N * DEFAULT_RACK.servers
_SRV = DEFAULT_RACK.servers
_LOAD1 = f"{100 * psu_load(1):.1f}"


def layer_map(anatomy: OobAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        r.id: (_SWITCH if r.kind in _SWITCH_KINDS else _OUTSIDE)
        for r in anatomy.regions
    }


def build_tour(anatomy: OobAnatomy) -> Tour:
    """The S3248T-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="the-other-network",
            title="The network that looks after the others",
            script=L(
                novice=(
                    "This picture shows a row of three racks and the "
                    "small network that looks after them. Every server "
                    "has a helper computer inside that stays on even "
                    "when the server is off; Dell calls it iDRAC. Staff "
                    "use it to restart a server or see what broke "
                    "without walking to it. Each one has its own network "
                    "socket, and so do the data switches and the power "
                    "strips. The long box in the middle is the switch "
                    "all of those plug into: a Dell PowerSwitch "
                    "S3248T-ON. Top right, drawn apart, is the main data "
                    "network. Everything is switched off for now."
                ),
                standard=(
                    "One row, top to bottom: the site's management core, "
                    "two 100 GbE uplinks, one PowerSwitch S3248T-ON with "
                    "a supply at each end, and three racks of management "
                    "endpoints: iDRACs, data-switch management ports, "
                    "PDUs. The data fabric is drawn apart, top right, "
                    "with no line to anything. Dark. The tour counts the "
                    "ports, then breaks things."
                ),
                expert=f"S3248T-ON as OOB switch, {_N} racks x {_PER} endpoints, data fabric disjoint. Dark.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="forty-eight-sockets",
            title="Forty-eight sockets, and thirty-nine are taken",
            script=L(
                novice=(
                    f"The cables are in. Each rack needs {_PER} sockets: "
                    f"{_SRV} for the servers' helper computers, two for "
                    "its data switches, two for its power strips and one "
                    f"for its controller. Three racks make {_USED}. The "
                    f"switch has 48, so {_FREE} are left, and a fourth "
                    "rack does not fit. None of these cables is busy. A "
                    "login screen and a temperature reading are a "
                    "trickle. So this switch fills up long before it "
                    "slows down. The rack contents are an example; the "
                    "main page lets you change them."
                ),
                standard=(
                    f"{_N} racks x {_PER} endpoints = {_USED} of 48 "
                    f"copper ports, {_FREE} spare; a fourth rack needs "
                    f"{_PER} and does not fit. Offered load is bounded "
                    f"at {_USED} Gb/s and is in practice a trickle. The "
                    "binding constraint on a management switch is its "
                    "port count. The per-rack counts are illustrative."
                ),
                expert=f"{_USED}/48 ports, {_FREE} spare. Port-bound, not bandwidth-bound.",
            ),
            camera=frame("switch", *_RACKS),
            region_ids=["switch", *_RACKS],
            layer_reveal=_OUTSIDE,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="wider-above-than-below",
            title="Wider above than everything below",
            script=L(
                novice=(
                    "Now the two fast links at the top are connected, "
                    "and staff anywhere on site can reach every piece of "
                    "equipment. Each link carries 100 gigabits per "
                    "second. All 48 front sockets together add up to 48. "
                    "So the way up is about four times wider than "
                    "everything below it, and either link would do alone. "
                    f"Add every socket on the box and you get "
                    f"{port_sum_gbps()}. Dell's own figure for the switch "
                    f"is {FABRIC_GBPS}, which is that sum counted in both "
                    "directions. It is a rare case where a spec sheet "
                    "adds up exactly."
                ),
                standard=(
                    f"Both uplinks up: {_USED} of {_USED} endpoints "
                    f"reachable. {downlink_gbps()} Gb/s of copper "
                    f"against {uplink_gbps()} Gb/s of uplink, so one "
                    "uplink alone exceeds the copper side and the second "
                    "is for survival. Port sum 48 + 40 + 200 = "
                    f"{port_sum_gbps()} Gb/s; twice that is Dell's "
                    f"{FABRIC_GBPS} Gb/s full-duplex fabric capacity."
                ),
                expert=(
                    f"{downlink_gbps()}G down / {uplink_gbps()}G up; "
                    f"port sum {port_sum_gbps()}G = {FABRIC_GBPS}G FD / 2."
                ),
            ),
            camera=frame("mgmt-core", "uplinks", "switch", "psu-1", "psu-2"),
            region_ids=["mgmt-core", "uplinks", "switch"],
            layer_reveal=_OUTSIDE,
            trace_cursor=4,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next, the main data network breaks in rack 2: "
                        "its two big data switches stop passing traffic. "
                        f"Rack 2 has {_SRV} servers. How many of the "
                        f"row's {_IDRACS} helper computers can staff "
                        "still reach through this switch?"
                    ),
                    standard=(
                        "Both data-fabric switches in rack 2 stop "
                        f"forwarding. How many of the {_IDRACS} iDRACs "
                        "stay reachable through the S3248T-ON?"
                    ),
                    expert="Rack 2's leaves stop forwarding: iDRACs reachable over OOB?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            f"All {_IDRACS}. Their cables go to this "
                            "switch, not to the data switches"
                        ),
                        standard=f"All {_IDRACS}: no management frame crosses the data fabric",
                        expert=f"{_IDRACS}/{_IDRACS}",
                    )),
                    TourChoice(text=L(
                        novice=(
                            f"{_IDRACS - _SRV}. The {_SRV} in rack 2 go "
                            "quiet with their servers"
                        ),
                        standard=f"{_IDRACS - _SRV}: rack 2's {_SRV} go with its fabric",
                        expert=f"{_IDRACS - _SRV}/{_IDRACS}",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "None. A broken data network takes "
                            "management down with it"
                        ),
                        standard="None: management follows the data network down",
                        expert=f"0/{_IDRACS}",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"All {_IDRACS}. Each helper computer has its "
                        "own cable to the management switch, and that "
                        "switch has its own links upward. Nothing on "
                        "that path touches the data switches. The second "
                        f"answer, {_IDRACS - _SRV}, is what you get when "
                        "helper computers share the servers' main "
                        "network cables instead."
                    ),
                    standard=(
                        f"All {_IDRACS}. Dedicated iDRAC ports land on "
                        "the S3248T-ON and its uplinks go to the "
                        "management core, so the path shares nothing "
                        f"with the data fabric. {_IDRACS - _SRV} is the "
                        "in-band answer."
                    ),
                    expert=f"{_IDRACS}: OOB is disjoint. {_IDRACS - _SRV} is the in-band case.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The data fabric is down, and every iDRAC answers",
            script=L(
                novice=(
                    "A mistaken change has stopped rack 2's two data "
                    f"switches. The {_SRV} servers there are cut off "
                    "from the main network. Look at the management "
                    f"switch: nothing changed. All {_USED} cables are "
                    f"still live, and all {_IDRACS} helper computers "
                    "still answer. So do the management sockets of the "
                    "two broken switches, which is how someone logs in "
                    "and undoes the change. This is what the separate "
                    "network is for. If the helper computers had shared "
                    f"the main network's cables, the {_SRV} in rack 2 "
                    "would have gone quiet at the moment they were "
                    "needed."
                ),
                standard=(
                    "Both data-fabric switches in rack 2 stop "
                    f"forwarding. Endpoints reachable stays {_USED} of "
                    f"{_USED}; iDRACs cut off stays 0. The out-of-band "
                    "path (dedicated port, S3248T-ON, uplinks, "
                    "management core) shares nothing with the fabric, "
                    "and the failed switches are repaired through their "
                    "own management ports on this switch. In-band, over "
                    f"the fabric, {_SRV} iDRACs would be cut off."
                ),
                expert=(
                    f"Fabric down in rack 2: OOB {_USED}/{_USED} "
                    f"reachable, 0 iDRACs lost; in-band loses {_SRV}."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["mgmt-core", "uplinks", "switch", *_RACKS, "data-fabric"],
            layer_reveal=_OUTSIDE,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="one-supply-is-enough",
            title="One supply is pulled",
            script=L(
                novice=(
                    "The data switches are fixed. Now a technician pulls "
                    "out one of the management switch's two power "
                    "supplies to replace it. The other carries on "
                    f"alone. Each supply can give {PSU_WATTS} watts, and "
                    f"Dell says the switch never draws more than "
                    f"{MAX_WATTS}. That is {_LOAD1} percent of one "
                    "supply at the very most, so there is no moment when "
                    "one is not enough. Dell's product page sells the "
                    "second supply as an option. For a switch people "
                    "reach for during an outage, it is the option to "
                    "take."
                ),
                standard=(
                    f"One supply is hot-swapped out. The other carries "
                    f"Dell's {MAX_WATTS} W maximum at {MAX_WATTS} / "
                    f"{PSU_WATTS} = {_LOAD1}% of its rating, at any "
                    "input in Dell's 100 to 240 VAC range. No port "
                    "drops. Dell's product page lists the redundant "
                    "supply as optional; the figure is the maximum draw, "
                    "not a measurement."
                ),
                expert=f"PSU pull: {MAX_WATTS}/{PSU_WATTS} W = {_LOAD1}% on the survivor.",
            ),
            camera=frame("psu-1", "switch", "psu-2", "uplinks"),
            region_ids=["psu-2", "switch"],
            layer_reveal=_OUTSIDE,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-socket-fails",
            title="A socket fails, and a spare pays for it",
            script=L(
                novice=(
                    "One front socket has stopped working: the red "
                    "square. It led to a power strip in rack 3, and that "
                    "power strip can no longer be reached. Two supplies "
                    "and two upward links did not help, because each "
                    "piece of equipment has only one cable to this "
                    "switch. What helps is a free socket. There are "
                    f"{_FREE}, and moving the cable to one of them "
                    "brings the power strip back. This is why you do not "
                    "plan a management switch to be full."
                ),
                standard=(
                    "A copper port fails and its endpoint, a PDU in rack "
                    f"3, drops: {_USED - 1} of {_USED} reachable, every "
                    "iDRAC still up. Management endpoints are "
                    "single-homed, so redundant supplies and uplinks do "
                    "nothing for a port failure. The remedy is a spare "
                    f"port: {_FREE} before the re-patch, {_FREE - 1} "
                    "after."
                ),
                expert=f"Port fails: {_USED - 1}/{_USED}; single-homed, fixed from the {_FREE} spares.",
            ),
            camera=frame("switch", "rack-3", "psu-2", pad=1.5),
            region_ids=["switch", "rack-3"],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=26_000,
        ),
        TourStep(
            id="what-got-spent",
            title="What ran out, and what never came close",
            script=L(
                novice=(
                    "Everything can be reached again. Think about what "
                    "this switch was short of. Not speed: the links "
                    "upward were four times wider than everything "
                    "below. Not power: one supply was always enough. "
                    f"It was short of sockets from the start, {_USED} "
                    "taken out of 48, and one more is gone now. And "
                    "through a broken data network, a pulled supply and "
                    "a dead socket, no helper computer was ever cut off."
                ),
                standard=(
                    f"Whole again: {_USED} of {_USED} reachable, "
                    f"{_FREE - 1} ports spare, one failed. Across the "
                    f"trace the uplinks stayed about four times wider "
                    f"than the copper, one supply never passed {_LOAD1}% "
                    "at maximum draw, and iDRACs cut off was 0 on every "
                    "step. The only budget that moved was the port "
                    "count."
                ),
                expert=f"Spares {_FREE} -> {_FREE - 1}; bandwidth and PSU headroom untouched; 0 iDRACs lost.",
            ),
            camera=whole_map(anatomy),
            region_ids=["mgmt-core", "uplinks", "switch", "psu-1", "psu-2", *_RACKS],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="s3248t-tour",
        title="The switch that answers when the fabric does not",
        intro=L(
            novice=(
                "A guided walk through the small network that looks "
                "after a row of racks: what its switch runs out of, and "
                "what it keeps doing when the main network, a power "
                "supply and one of its own sockets fail. Watch, or pause "
                "and click anything; the tour waits for you."
            ),
            standard=(
                "A narrated walk from one dark S3248T-ON to an "
                "out-of-band network for three racks, then through a "
                "data-fabric fault, a supply pull and a port failure. "
                "Watch it play, or pause and explore; Resume tour brings "
                "the camera back."
            ),
            expert="Narrated S3248T-ON out-of-band walk-through. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: OobAnatomy) -> TourResponse:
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
