"""The narrated tour of a PowerSwitch S5224F-ON pair — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
from two dark switches, through the 1.5:1 sum on one faceplate, the two
uplink ports the pair link takes (the signature beat), the rack's way out,
a reload on one switch, and back to the whole rack. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``).

Every claim the scripts make is one the engine or the anatomy already makes;
the trace index named in each beat is the step whose description says the
same thing. The numbers are read from ``app.budget``.

Layers (region id -> layer):

    0  the boxes: spines, uplinks, switches, their power, servers
    1  what joins the pair: the pair link and the heartbeat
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
    BUILD_BY_ID,
    MAX_WATTS,
    SFP28_GBPS,
    TYPICAL_WATTS,
    build_budget,
    oversub,
)
from .leveling import L
from .models import FabricAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "redundancy-paid-in-uplinks"

_BOXES = 0
_PAIRING = 1

_PAIRING_KINDS = {"interconnect", "backup"}
_SWITCHES = ["switch-a", "switch-b"]
_SERVERS = [f"server-{i:02d}" for i in range(1, 25)]

_ALONE = oversub()
_PAIR = build_budget(BUILD_BY_ID["vlt-pair-100g"])
_ONE = build_budget(BUILD_BY_ID["vlt-pair-100g-one-link"])
_RACK = 2 * _PAIR.up_gbps
_R0, _R, _R1 = f"{_ALONE.ratio:g}", f"{_PAIR.ratio:g}", f"{_ONE.ratio:g}"


def layer_map(anatomy: FabricAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        r.id: (_PAIRING if r.kind in _PAIRING_KINDS else _BOXES)
        for r in anatomy.regions
    }


def build_tour(anatomy: FabricAnatomy) -> Tour:
    """The S5224F-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    switch_frame = frame("power-a", *_SWITCHES, "power-b")
    rack_frame = frame("uplinks", *_SWITCHES, *_SERVERS)

    steps = [
        TourStep(
            id="two-at-the-top",
            title="Two switches at the top of a rack",
            script=L(
                novice=(
                    "This is one rack of servers. At the top of the picture "
                    "are two bigger switches that lead to the rest of the "
                    "network. In the middle are two Dell PowerSwitch "
                    "S5224F-ON switches. They are drawn side by side so you "
                    "can compare them; in a real rack one sits above the "
                    "other. At the bottom are 24 servers, and each has two "
                    "cables: one to each switch. Everything is switched "
                    "off. The tour is about one sum you can do from the "
                    "front of the switch, and what happens to it when you "
                    "buy a second switch."
                ),
                standard=(
                    "One rack, top to bottom: two spines, the routed 100 "
                    "GbE uplinks, two PowerSwitch S5224F-ON (drawn side by "
                    "side; each is a full-width 1U) and 24 servers with one "
                    "25 GbE cable to each switch. Dark. The tour does the "
                    "faceplate arithmetic, then shows what a pair takes "
                    "out of it."
                ),
                expert="2 x S5224F-ON ToR, 24 dual-homed hosts, 2 spines. Dark.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOXES,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="two-power-figures",
            title="Two power figures, and nothing in between",
            script=L(
                novice=(
                    "These end blocks are each switch's power supplies and "
                    f"fans. Dell's sheet gives two numbers: about "
                    f"{TYPICAL_WATTS} watts in typical use and {MAX_WATTS} "
                    "at most. It does not say how the difference splits "
                    "between the plug-in optical parts, the fans and heavy "
                    "traffic, so this twin shows the two numbers as a range "
                    "and does not make up the rest. The figures come from "
                    "notes on the sheet, which could not be opened today."
                ),
                standard=(
                    "Each switch has two AC supplies and four fan modules. "
                    f"Dell's S5200-ON sheet lists {TYPICAL_WATTS} W typical "
                    f"and {MAX_WATTS} W maximum (quoted in the spec; the "
                    "sheet refused this project, so not re-read). It does "
                    "not split the difference, so the twin draws a band and "
                    "puts no watts on a step."
                ),
                expert=f"{TYPICAL_WATTS} W typ / {MAX_WATTS} W max (quoted, not re-read); no per-step watts.",
            ),
            camera=switch_frame,
            region_ids=["power-a", "power-b"],
            layer_reveal=_BOXES,
            trace_cursor=1,
            duration_ms=22_000,
        ),
        TourStep(
            id="count-the-way-out",
            title=f"{_ALONE.down_gbps} in, {_ALONE.up_gbps} out: one switch alone",
            script=L(
                novice=(
                    "Every port is up. Do the sum on one switch. 24 server "
                    f"ports at 25 gigabits per second is {_ALONE.down_gbps}. "
                    f"Four upward ports at 100 is {_ALONE.up_gbps}. So if "
                    "every server sent out of the rack at full speed at "
                    f"once, {_ALONE.up_gbps} could leave and the rest would "
                    f"wait. That is {_R0} to 1. Each upward port is four "
                    "times as fast as a server port. The number comes out "
                    "this way because there are only four of them. The two "
                    "switches are not a pair yet, so each server can use "
                    "only one of its two cables."
                ),
                standard=(
                    "All ports up, each switch standalone with all four "
                    f"QSFP28 ports on the spines. Per switch: 24 x 25 = "
                    f"{_ALONE.down_gbps} Gb/s down, 4 x 100 = "
                    f"{_ALONE.up_gbps} Gb/s up, {_R0}:1, computed from the "
                    "port counts. The uplink count sets the ratio, not the "
                    "port speed. Without a pair each server's bond "
                    "aggregates to one partner, so it runs on one 25 GbE "
                    "link."
                ),
                expert=f"{_ALONE.down_gbps}G / {_ALONE.up_gbps}G = {_R0} per switch. No VLT: 1 x 25G live per host.",
            ),
            camera=rack_frame,
            region_ids=["uplinks", *_SWITCHES, *_SERVERS],
            layer_reveal=_BOXES,
            trace_cursor=3,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next the two switches become a pair, and they need "
                        "cables between them. In this rack two of each "
                        "switch's four upward ports are used for that. The "
                        f"servers can still send {_ALONE.down_gbps} gigabits "
                        "per second into each switch. What does the sum "
                        "become?"
                    ),
                    standard=(
                        "The pair link takes two of the four QSFP28 ports "
                        f"on each switch. {_ALONE.down_gbps} Gb/s still "
                        "arrives from the servers. What is the "
                        "oversubscription per switch?"
                    ),
                    expert="VLTi on 2 of 4 QSFP28 per peer: ratio?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            f"{_R} to 1. Two ports are left, "
                            f"{_PAIR.up_gbps} gigabits, for "
                            f"{_PAIR.down_gbps} coming in"
                        ),
                        standard=f"{_R}:1: {_PAIR.down_gbps} down, {_PAIR.up_gbps} up",
                        expert=f"{_R}.0",
                    )),
                    TourChoice(text=L(
                        novice=(
                            f"Still {_R0} to 1, because the ports are just "
                            "as fast as they were"
                        ),
                        standard=f"Still {_R0}:1: the port speed has not changed",
                        expert=f"{_R0}, unchanged",
                    )),
                    TourChoice(text=L(
                        novice=(
                            f"{_R1} to 1, because the two switches share "
                            "the cost between them"
                        ),
                        standard=f"{_R1}:1: the pair shares the cost",
                        expert=f"{_R1}.0, shared",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Count what is left. Four ports minus two is two, "
                        f"and two times 100 is {_PAIR.up_gbps}. "
                        f"{_PAIR.down_gbps} coming in over {_PAIR.up_gbps} "
                        f"going out is {_R} to 1. The ports did not get "
                        "slower; half of them stopped leading out of the "
                        "rack. Each switch pays this, so there is nothing "
                        "to share."
                    ),
                    standard=(
                        f"(4 - 2) x 100 = {_PAIR.up_gbps} Gb/s up against "
                        f"{_PAIR.down_gbps} down is {_R}:1 on each switch. "
                        "With four uplink ports, each one given to the pair "
                        "link is a quarter of the way out."
                    ),
                    expert=f"{_PAIR.down_gbps}/{_PAIR.up_gbps} = {_R}, per peer.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Two of four uplink ports go to the pair",
            script=L(
                novice=(
                    "The two switches join into a pair, so each server can "
                    "use both of its cables as one. The cables between the "
                    "switches plug into two of the four upward ports on "
                    "each, drawn here in blue. That leaves two ports, "
                    f"{_PAIR.up_gbps} gigabits per second, for the way out "
                    f"against {_PAIR.down_gbps} coming in: {_R} to 1 where "
                    f"one switch alone was {_R0} to 1. This is the one idea "
                    "of this switch. It has only four ports leading out, "
                    "so how many there are matters more than how fast they "
                    "are, and a second switch is paid for out of them."
                ),
                standard=(
                    "VLT forms: two QSFP28 ports per switch become the pair "
                    "link and a heartbeat runs over management. (4 - 2) x "
                    f"100 = {_PAIR.up_gbps} Gb/s up against "
                    f"{_PAIR.down_gbps} down, {_R}:1 from {_R0}:1, computed "
                    "from the port roles. Every server's bond is now 2 x 25 "
                    "GbE. The uplink count, not the speed, sets the rack's "
                    "oversubscription, and redundancy is paid for out of "
                    f"it. One port instead of two would be {_R1}:1 on a "
                    "single cable."
                ),
                expert=(
                    f"VLTi 2 x 100G: {_PAIR.up_gbps}G up, {_R} (was {_R0}). "
                    f"1 x 100G: {_R1}. Uplink count sets the ratio."
                ),
            ),
            camera=frame("uplinks", *_SWITCHES, "vlt-link", "heartbeat"),
            region_ids=["uplinks", *_SWITCHES, "vlt-link", "heartbeat"],
            layer_reveal=_PAIRING,
            trace_cursor=4,
            duration_ms=32_000,
        ),
        TourStep(
            id="no-more-way-out-than-one-switch",
            title="Two switches, and the same way out as one",
            script=L(
                novice=(
                    "The rack is at work, every server on two cables at 50 "
                    "gigabits per second. Now add up the way out across "
                    f"both switches: {_PAIR.up_gbps} and {_PAIR.up_gbps} is "
                    f"{_RACK}. That is exactly what one switch alone had "
                    "with all four ports leading out. The second switch "
                    "did not add any way out of the rack. What it bought "
                    "is a second cable for every server, and the next step "
                    "shows why that is worth having."
                ),
                standard=(
                    f"Steady service: 24 servers at 2 x {SFP28_GBPS} Gb/s. "
                    f"The rack's uplink is 2 x {_PAIR.up_gbps} = {_RACK} "
                    "Gb/s, the same as one switch alone with four ports "
                    "up. The pair spends a second switch on a second link "
                    "per server and a reload nobody notices, not on more "
                    "uplink."
                ),
                expert=f"Rack uplink 2 x {_PAIR.up_gbps}G = {_RACK}G = one switch standalone.",
            ),
            camera=rack_frame,
            region_ids=["uplinks", *_SWITCHES, *_SERVERS],
            layer_reveal=_PAIRING,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-switch-reloads",
            title="One switch reloads, and nobody is cut off",
            script=L(
                novice=(
                    "A day later switch B restarts to load new software. "
                    "Every server loses one of its two cables and carries "
                    "on through switch A at 25 gigabits per second, half "
                    "its usual speed. Servers with no connection: zero. "
                    f"The way out of the rack is down to {_PAIR.up_gbps} "
                    "gigabits per second, because switch A's two pair-link "
                    "ports are waiting for a partner that is not there. A "
                    "rack with only one switch would have all 24 servers "
                    "offline until the restart finished."
                ),
                standard=(
                    "Switch B reloads for an upgrade. Every bond drops to "
                    f"its member on switch A: servers down 0, "
                    f"{SFP28_GBPS} Gb/s each, half their bandwidth. The "
                    f"rack's uplink halves from {_RACK} to {_PAIR.up_gbps} "
                    f"Gb/s and switch A runs at {_R}:1; its pair-link ports "
                    "carry nothing while the peer is away. On one "
                    "S5224F-ON the same reload takes all 24 servers down."
                ),
                expert=(
                    f"B reload: LAGs to 1 member, {SFP28_GBPS}G/host, rack "
                    f"uplink {_RACK}G -> {_PAIR.up_gbps}G. 0 down vs 24."
                ),
            ),
            camera=rack_frame,
            region_ids=["uplinks", "switch-a", *_SERVERS],
            layer_reveal=_PAIRING,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="held-until-it-catches-up",
            title="Back in the pair, not yet forwarding",
            script=L(
                novice=(
                    "Switch B is running again and has found switch A. It "
                    "does not open its server ports yet. First it copies "
                    "from switch A the list of which computer is where, so "
                    "that it does not send data to the wrong place. For "
                    "this short while the rack still runs on switch A "
                    "alone."
                ),
                standard=(
                    "Switch B is back on the new version and rejoins the "
                    "VLT domain. Its server ports are held down while it "
                    "syncs tables over the pair link (delay-restore; its "
                    "default was not read for this twin). Every bond is "
                    "still on one member."
                ),
                expert="B rejoins; VLT ports held (delay-restore). Still 1 member/host.",
            ),
            camera=switch_frame,
            region_ids=[*_SWITCHES, "vlt-link", "heartbeat"],
            layer_reveal=_PAIRING,
            trace_cursor=8,
            duration_ms=20_000,
        ),
        TourStep(
            id="whole-again",
            title="Whole again, and what it cost",
            script=L(
                novice=(
                    "Back to normal. Servers with no connection never rose "
                    "above zero. The price of that is on the front of each "
                    f"switch: {_R} to 1, all the time, where one switch "
                    f"alone would be {_R0} to 1, and half of every "
                    "server's speed for the minutes switch B was away. One "
                    "switch would have been cheaper and would have taken "
                    "the rack offline for the update."
                ),
                standard=(
                    "Whole again. Servers down 0 on every step. The ledger: "
                    f"{_R}:1 per switch against {_R0}:1 standalone, always; "
                    "half of every server's bandwidth and half the rack's "
                    "uplink during the reload. One switch would have been "
                    f"{_R0}:1 and taken all 24 servers down."
                ),
                expert=f"0 down throughout; cost {_R} vs {_R0} + 50% BW during reload.",
            ),
            camera=whole_map(anatomy),
            region_ids=["spine-1", "spine-2", "uplinks", *_SWITCHES,
                        "vlt-link", "heartbeat", *_SERVERS],
            layer_reveal=_BOXES,
            trace_cursor=9,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="s5224f-tour",
        title="Four ports out of the rack, and what a second switch takes",
        intro=L(
            novice=(
                "A guided walk through one rack: a sum on the front of a "
                "switch, what having two of them does to it, and what the "
                "second one buys when a switch has to restart. Watch, or "
                "pause and click anything; the tour waits for you."
            ),
            standard=(
                "A narrated walk from two dark S5224F-ON switches to a VLT "
                "pair at 3:1 and a reload with no server down. Watch it "
                "play, or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated S5224F-ON pair walk-through. Pause to explore.",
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
