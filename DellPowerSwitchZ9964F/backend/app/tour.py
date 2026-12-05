"""The narrated tour of the PowerSwitch Z9964F-ON — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on one switch opened up along the bottom of the map, move up into the
two-tier fabric its radix builds, and end on the whole picture. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``two-tiers-not-three``: at 131,072 endpoints the
fabric is still two tiers on 768 switches, where a radix-256 chip needs
three tiers and 2,560. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; the trace index named in
each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``FabricAnatomy`` is unchanged:

    0  one switch, opened: power and cooling, the ASIC, the ports, SONiC
    1  the fabric those switches build: ghost tier, spines, manager, links,
       leaves and GPU pods
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import FabricAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "two-tiers-not-three"

_SWITCH = 0
_FABRIC = 1

_SWITCH_KINDS = {"chassis", "asic", "ports", "nos"}
_SPINES = [f"spine-s{i}" for i in range(1, 5)]
_LEAVES = [f"leaf-l{i}" for i in range(1, 9)]
_PODS = [f"pod-p{i}" for i in range(1, 9)]


def layer_map(anatomy: FabricAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_SWITCH if r.kind in _SWITCH_KINDS else _FABRIC)
        for r in anatomy.regions
    }


def build_tour(anatomy: FabricAnatomy) -> Tour:
    """The Z9964F-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    fabric_frame = frame("ghost-tier", "manager", *_PODS)

    steps = [
        TourStep(
            id="one-switch-one-fabric",
            title="One switch, and the network it makes",
            script=L(
                novice=(
                    "This map shows two things at once. Along the bottom is a "
                    "single Dell PowerSwitch Z9964F-ON, opened up: the box "
                    "that passes data between GPUs, the chips that train AI. "
                    "Above it is the network that thousands of these switches "
                    "build together, with GPU servers at the bottom and two "
                    "layers of switches above them. At the very top is a "
                    "dashed row that is never built. By the end of the tour "
                    "you will see why this switch lets you leave that row "
                    "out. Everything is dark for now."
                ),
                standard=(
                    "Two views on one map. Along the bottom, one PowerSwitch "
                    "Z9964F-ON opened up: power and cooling, the Broadcom "
                    "Tomahawk 6 ASIC, 64 port cages, and SONiC. Above it, "
                    "the two-tier leaf/spine fabric those switches build, "
                    "GPU pods at the bottom, SmartFabric Manager beside the "
                    "spines. The dashed row at the top is a tier a lower-radix "
                    "switch would need and this one does not. Dark for now."
                ),
                expert=(
                    "Bottom: one Z9964F-ON. Above: its two-tier Clos. Top: "
                    "the absent third tier. Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SWITCH,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="tomahawk-six",
            title="A 102.4 Tb/s chip, and the software that drives it",
            script=L(
                novice=(
                    "Here is the inside of one switch. On the left, power "
                    "supplies and fans; the liquid-cooled version pipes "
                    "coolant over the chip instead. In the middle is the chip "
                    "that does the switching, Broadcom's Tomahawk 6, which "
                    "can move 102.4 terabits every second, twice its "
                    "predecessor. On the right is SONiC, the switch's "
                    "operating system: open-source software, first written "
                    "for giant cloud data centers, which Dell supports. It "
                    "has just started and taken charge of the chip."
                ),
                standard=(
                    "One switch, opened. Power and cooling on the left (3U "
                    "air-cooled, or 2U direct liquid cooled on the "
                    "Z9964FL-ON), the Tomahawk 6 in the middle at 102.4 Tb/s, "
                    "twice the Tomahawk 5, and Enterprise SONiC Distribution "
                    "by Dell Technologies on the right. SONiC has booted, "
                    "brought the ASIC out of reset and loaded its tables. The "
                    "ports have not yet been told what speed to run."
                ),
                expert=(
                    "TH6 102.4T; Enterprise SONiC up, ASIC out of reset. "
                    "Ports unconfigured."
                ),
            ),
            camera=frame("chassis", "asic", "ports", "nos"),
            region_ids=["chassis", "asic", "nos"],
            layer_reveal=_SWITCH,
            trace_cursor=2,
            duration_ms=24_000,
        ),
        TourStep(
            id="breakout-sets-the-radix",
            title="Breakout sets the radix",
            script=L(
                novice=(
                    "The front of the switch has 64 sockets, each able to "
                    "carry 1.6 terabits a second. Each one can be split into "
                    "eight slower connections of 200 gigabits. Split them all "
                    "and the switch has 512 connections instead of 64. The "
                    "total speed does not change; what changes is how many "
                    "different places the switch can connect to directly. "
                    "That number is called the radix. Keep it in mind: 512. "
                    "A chip with half the capacity, split the same way, has "
                    "256."
                ),
                standard=(
                    "SONiC breaks each of the 64 OSFP224 cages (1.6 Tb/s, "
                    "eight 200G-class lanes) into eight 200 Gb/s ports: 512 "
                    "in all. Capacity is unchanged; the radix, the number of "
                    "neighbours the switch can reach directly, is now 512. A "
                    "51.2 Tb/s chip at the same link speed gets 256. The "
                    "radix, not the speed, is what decides how many tiers a "
                    "fabric needs."
                ),
                expert=(
                    "64 x 1.6T to 512 x 200G: k = 512. A 51.2T chip at 200G: "
                    "k = 256."
                ),
            ),
            camera=frame("asic", "ports"),
            region_ids=["asic", "ports"],
            layer_reveal=_SWITCH,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="every-lane-trains",
            title="The honest cost: 512 links per box",
            script=L(
                novice=(
                    "Now all 512 connections must be tuned, each agreeing with "
                    "the device at the other end how to send signals cleanly "
                    "at 200 gigabits a second. This is the slowest part of the "
                    "whole trace, and it is the honest price of so many "
                    "connections per switch: the network will need fewer "
                    "switches, but each one carries 512 cables, and every one "
                    "has to work. Across the network above, every switch is "
                    "doing the same thing at the same time."
                ),
                standard=(
                    "Link training, the longest stage in the trace. Each of "
                    "512 lanes runs 200G-class PAM4 and tunes its equalizers "
                    "until forward error correction can cover what is left. "
                    "This is where high radix pays: fewer switches in the "
                    "fabric, but 512 link ends in every box to train, cable "
                    "and watch. The leaves and spines above are training in "
                    "parallel."
                ),
                expert=(
                    "512 lanes, 212.5G PAM4, EQ + FEC margin. Max dwell. "
                    "Fewer boxes, more link ends per box."
                ),
            ),
            camera=frame("ports", *_LEAVES, pad=1.0),
            region_ids=["ports", "optics-band", *_LEAVES, *_SPINES],
            layer_reveal=_SWITCH,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="leaf-and-spine",
            title="Leaves, spines, and a manager beside them",
            script=L(
                novice=(
                    "Now the view moves up to the network. Dell's SmartFabric "
                    "Manager, the small box to the right of the top row, "
                    "gives each switch a job. Leaves, the middle row, each "
                    "connect to a group of GPU servers below. Spines, the top "
                    "row, connect every leaf to every other. Any GPU can reach "
                    "any other by going up to a spine and back down: at most "
                    "three switches on the way. The manager sets all this up "
                    "but never carries any of the data itself. This first "
                    "build joins 16,384 GPU network ports with 96 switches."
                ),
                standard=(
                    "SmartFabric Manager for SONiC applies an AI factory "
                    "blueprint: leaf and spine roles, a full mesh from every "
                    "leaf to every spine, routing. It is drawn small and "
                    "beside the spines because it builds the fabric and no "
                    "packet crosses it. The result is a non-blocking two-tier "
                    "Clos: each leaf spends 256 ports on endpoints and 256 on "
                    "spines. First pod: 16,384 endpoint ports on 96 switches, "
                    "any pair three hops apart. A 51.2T fabric would also be "
                    "two tiers here, with 192."
                ),
                expert=(
                    "SFM builds 2-tier Clos, 256 down / 256 up. N = 16,384: "
                    "96 switches (k = 256: 192), both 2 tiers."
                ),
            ),
            camera=fabric_frame,
            region_ids=["manager", *_SPINES, *_LEAVES, *_PODS],
            layer_reveal=_FABRIC,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="k-squared-over-two",
            title="Why the ceiling is k squared over two",
            script=L(
                novice=(
                    "Here is the arithmetic behind the whole idea. Each leaf "
                    "uses half its connections for GPUs and half to reach the "
                    "spines. Each spine uses all of its connections to reach "
                    "leaves. So with 512 connections per switch, there can be "
                    "512 leaves, each with 256 GPU ports: 512 times 256, which "
                    "is 131,072. With 256 connections per switch the same "
                    "sum gives only 32,768, and the network has now grown to "
                    "exactly that size. The smaller switch is full."
                ),
                standard=(
                    "The arithmetic. A spine has k ports, so the fabric can "
                    "have k leaves; a leaf gives half its ports to endpoints. "
                    "Two tiers therefore reach k x k / 2 endpoints: 131,072 "
                    "at k = 512, 32,768 at k = 256. The fabric has just grown "
                    "to 32,768, so the counterfactual 51.2T fabric (384 "
                    "switches) is exactly full, and this one (192 switches) "
                    "has used a quarter of its reach."
                ),
                expert=(
                    "Ceiling k²/2: 131,072 (k = 512) vs 32,768 (k = 256). "
                    "N = 32,768: CF full at 384; ours 192."
                ),
            ),
            camera=fabric_frame,
            region_ids=[*_SPINES, *_LEAVES, *_PODS],
            layer_reveal=_FABRIC,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-ghost-lights",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The other network, built from switches with half as many "
                        "ports, has just had to add a third layer of switches. Ours "
                        "has two layers and is half full. Now the number of devices "
                        "doubles once more, to 131,072, which is exactly the most "
                        "that two layers of our switch can hold. What do you think "
                        "happens to our network?"
                    ),
                    standard=(
                        "The radix-256 fabric has just grown a third tier. This "
                        "fabric is at half its ceiling. Doubled again to 131,072 "
                        "endpoints, exactly its two-tier ceiling, what happens to it?"
                    ),
                    expert=(
                        "N doubles to 131,072 = k²/2 at k = 512. Tier count and "
                        "worst-case hops?"
                    ),
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It stays at two layers. It needs more switches, but any two "
                            "devices are still at most three switches apart"
                        ),
                        standard=(
                            "It stays two tiers: more leaves and spines, and still no "
                            "more than three hops between any two endpoints"
                        ),
                        expert=(
                            "Still t = 2, three hops worst case"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It also needs a third layer now, because a network that is "
                            "exactly full has no ports left to connect anything"
                        ),
                        standard=(
                            "It needs a third tier too: at the ceiling the spines have no "
                            "ports left"
                        ),
                        expert=(
                            "t = 3; spines out of ports at the ceiling"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It stays at two layers, but the longest route grows to five "
                            "switches because there are so many more of them"
                        ),
                        standard=(
                            "It stays two tiers, but worst-case paths lengthen to five "
                            "hops as the switch count doubles"
                        ),
                        expert=(
                            "t = 2, but five hops worst case"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "131,072 is exactly 512 times 512 divided by 2, the most that "
                        "two layers of a 512-port switch can reach. The network fits "
                        "it in two layers: 512 leaves and 256 spines, 768 switches "
                        "in all, and no two devices are more than three switches "
                        "apart. The network built from 256-port switches needs three "
                        "layers and 2,560 switches for the same job, with routes of "
                        "up to five switches. The extra row on the map stays unbuilt. "
                        "Having more ports on each switch removed a whole layer."
                    ),
                    standard=(
                        "131,072 endpoints, exactly 512 x 512 / 2, fit on two tiers: "
                        "512 leaves, 256 spines, 768 switches, and no two endpoints "
                        "more than three hops apart. The radix-256 fabric needs three "
                        "tiers, 2,560 switches and five hops. The ghost row stays "
                        "unbuilt. Radix removes a tier."
                    ),
                    expert=(
                        "N = 512 x 512 / 2: t = 2, 512 leaves, 256 spines, 768 "
                        "switches, three hops. Radix-256: t = 3, 2,560 switches, five "
                        "hops."
                    ),
                ),
            ),
            title="Past 32,768, the other fabric grows a tier",
            script=L(
                novice=(
                    "The network doubles to 65,536 GPU network ports, and the "
                    "dashed row at the top lights up. That row is what a "
                    "network of smaller switches would now need: a third "
                    "layer, because its spines have run out of connections "
                    "for new leaves. It would take 1,280 switches, against "
                    "384 for ours, and a message might have to cross five "
                    "switches instead of three. Our network is still two "
                    "layers, and still has room to double again."
                ),
                standard=(
                    "65,536 endpoints, and the ghost row lights. The radix-256 "
                    "fabric has passed its ceiling and needs a third tier: "
                    "1,280 switches, five-hop worst-case paths, and a third "
                    "full set of links. This fabric is still two tiers, 384 "
                    "switches, three hops, at half its ceiling. Doubling the "
                    "radix did not halve the switch count; it removed a tier."
                ),
                expert=(
                    "N = 65,536: CF t = 3, 1,280 sw, 5 hops; ours t = 2, 384, "
                    "3 hops."
                ),
            ),
            camera=fabric_frame,
            region_ids=["ghost-tier", *_SPINES, *_LEAVES, *_PODS],
            layer_reveal=_FABRIC,
            trace_cursor=7,
            duration_ms=26_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Two tiers, not three",
            script=L(
                novice=(
                    "This is the idea the switch is built around. The network "
                    "now joins 131,072 GPU network ports, exactly the most "
                    "that two layers of 512-connection switches can hold, and "
                    "it is still two layers: 768 switches, and any GPU at "
                    "most three switches away from any other. Built from the "
                    "half-size chip, the same network needs three layers and "
                    "2,560 switches, and some messages cross five. That is 70 "
                    "percent fewer boxes, a third fewer optical connections, "
                    "and about half the switch power by Dell's own maximum "
                    "figures. The dashed row stays empty. Radix removed a "
                    "tier."
                ),
                standard=(
                    "131,072 endpoints, exactly 512 x 512 / 2, on two tiers: "
                    "512 leaves, 256 spines, 768 switches, and no two "
                    "endpoints more than three hops apart. The radix-256 "
                    "fabric needs three tiers and 2,560 switches, five hops, "
                    "and 786,432 link ends against 524,288. That is 70% fewer "
                    "switches and a third fewer link ends by the twin's "
                    "count (Dell claims 66.7% and 40% under its own "
                    "assumptions), and about 3.8 MW against 7.3 MW of switch "
                    "nameplate maximum. The ghost row stays unbuilt. Radix "
                    "removes a tier."
                ),
                expert=(
                    "N = 512²/2: 768 sw, t = 2, 3 hops vs 2,560, t = 3, 5 "
                    "hops. -70% sw, -33% link ends, 3.8 vs 7.3 MW max."
                ),
            ),
            camera=fabric_frame,
            region_ids=["ghost-tier", *_SPINES, *_LEAVES, *_PODS],
            layer_reveal=_FABRIC,
            trace_cursor=8,
            duration_ms=40_000,
        ),
        TourStep(
            id="planes-past-the-ceiling",
            title="Past one plane's ceiling: more planes, not more tiers",
            script=L(
                novice=(
                    "The network is finished and carrying traffic, and the "
                    "manager has stepped out of the way. One more GPU port "
                    "would need a third layer even here, so this is the "
                    "ceiling. To go further, big clusters build several of "
                    "these networks side by side, called planes. Each GPU's "
                    "network card is split into several ports, and each port "
                    "joins a different plane. That is how Dell describes "
                    "networks past 100,000 GPUs that are still only two "
                    "layers deep. The switch is announced for the second half "
                    "of 2026."
                ),
                standard=(
                    "Steady state: two tiers, three hops, and SmartFabric "
                    "Manager out of the data path. One more endpoint would "
                    "need a third tier even at radix 512, so this is one "
                    "plane's ceiling. Past it, clusters add planes: an "
                    "800 Gb/s NIC runs as four 200 Gb/s ports, one per "
                    "plane, and each plane is this fabric. That is how Dell "
                    "and Broadcom describe two-tier fabrics past 100,000 "
                    "accelerators. Dell states global availability in the "
                    "second half of 2026."
                ),
                expert=(
                    "Steady; one plane at ceiling. >100k XPUs via multi-plane "
                    "2-tier. GA 2H26 (Dell)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["ghost-tier", *_SPINES, *_LEAVES, *_PODS],
            layer_reveal=_SWITCH,
            trace_cursor=9,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="z9964f-tour",
        title="Two tiers, not three",
        intro=L(
            novice=(
                "A guided walk from one switch to the network it builds, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk from one Z9964F-ON to the two-tier fabric it "
                "builds. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated switch-to-fabric walk-through. Pause to explore; resume restores framing.",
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
