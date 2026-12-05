"""The narrated tour of the PowerEdge XE9785L: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the 3 OU node, peel it from the parts reachable
from outside to the coolant loop and host and, last, the ring of eight GPUs
under their cold plates, pin the power-on trace at the moments that carry
the story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``every-pair-one-hop``: 28 Infinity Fabric links come
up together, every GPU pair one hop apart, and no switch anywhere between
them. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you reach from outside: drives, residual fans, NICs, iDRAC,
       busbar clip
    1  under the lid: the coolant supply and return, and the EPYC host
    2  the eight MI355X under their cold plates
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
from .models import NodeAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "every-pair-one-hop"

_OUTSIDE = 0
_LID_OFF = 1
_GPU_FIELD = 2

_GPUS = [f"gpu-g{i}" for i in range(1, 9)]
_NICS = [f"nic-g{i}" for i in range(1, 9)]
_COOLANT = ["coolant-supply", "coolant-return"]


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "gpu":
            layers[region.id] = _GPU_FIELD
        elif region.kind in {"coolant", "compute"}:
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The XE9785L tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="three-ou-from-above",
            title="Eight big GPUs in three rack units",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XE9785L, a server built for "
                    "artificial intelligence, seen from above with the front "
                    "on the left. It holds eight AMD graphics processors, "
                    "each able to use about as much power as a kettle, yet "
                    "it is only three rack units tall. That is possible "
                    "because liquid is piped straight onto the hottest chips. "
                    "Its air-cooled sibling, which carries the same eight "
                    "chips, is more than three times as tall. It is sitting "
                    "in its rack, connected, and still dark."
                ),
                standard=(
                    "This is the Dell PowerEdge XE9785L, seen from above with "
                    "the front on the left: eight AMD Instinct MI355X GPUs and "
                    "two EPYC processors in a 3 OU node. Each GPU can draw up "
                    "to 1,400 W, and cold plates fed from the rack's coolant "
                    "loop are what let that fit in three rack units; the "
                    "air-cooled XE9785 carries the same eight in 10U. The "
                    "node is blind-mated to the rack's manifold and busbar, "
                    "and dark."
                ),
                expert=(
                    "XE9785L, 3 OU DLC, top-down, front left. 8x MI355X at up "
                    "to 1,400 W, 2x EPYC. Blind-mated, dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="liquid-before-silicon",
            title="Liquid before silicon",
            script=L(
                novice=(
                    "We lift the lid. Along the top and bottom edges of the "
                    "chip area run the coolant supply and return: liquid "
                    "flows in along one, over metal plates pressed onto each "
                    "chip, and out along the other. Before any chip may "
                    "receive power, the rack checks that this liquid is "
                    "really flowing and that nothing leaks. The order matters "
                    "because a chip this hungry would overheat in moments "
                    "without it. First liquid, then electricity."
                ),
                standard=(
                    "With the lid off, the coolant supply and return run "
                    "along the edges of the GPU field, feeding a cold plate "
                    "on every GPU and CPU. The first step of power-on is not "
                    "electrical: the rack verifies flow through this node's "
                    "branch, about 20 litres per minute here (illustrative; "
                    "AMD recommends 2.1 L/min per GPU module), and the leak "
                    "sensors report dry, before any watt reaches silicon. "
                    "The XE9712 twin keeps the same order."
                ),
                expert=(
                    "Supply and return along the GPU field. Flow verified "
                    "(~20 L/min, illustrative) and leak-dry before the first "
                    "watt, as in XE9712."
                ),
            ),
            camera=frame(*_COOLANT, pad=0.0),
            region_ids=_COOLANT,
            layer_reveal=_LID_OFF,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="host-boots-first",
            title="The EPYC host boots before any GPU",
            script=L(
                novice=(
                    "Power arrives from a shared rail at the back of the "
                    "rack, and the ordinary computer inside starts first: two "
                    "AMD EPYC processors and 24 memory sticks. It checks "
                    "itself, tunes its memory and takes a roll call of "
                    "everything attached. To it, the eight AI chips are just "
                    "eight more devices, each on its own expansion link. "
                    "Everything they will be fed passes through here first, "
                    "but when they talk to each other, they leave this "
                    "computer out."
                ),
                standard=(
                    "Busbar power arrives, iDRAC10 wakes, and then the host "
                    "boots: two AMD EPYC 9005 processors and 24 DDR5 RDIMMs "
                    "run POST (power-on self-test), train memory and "
                    "enumerate PCIe. Each MI355X is, for now, a PCIe endpoint "
                    "on its own Gen5 x16 link. The host stages data and "
                    "launches work, but GPU-to-GPU traffic never passes "
                    "through it."
                ),
                expert=(
                    "Busbar, iDRAC10, then dual EPYC POST: DDR5 train, Gen5 "
                    "enumerate. OAMs are x16 endpoints; GPU-GPU bypasses the "
                    "host."
                ),
            ),
            camera=frame("host-cpus"),
            region_ids=["host-cpus"],
            layer_reveal=_LID_OFF,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="eight-gpus-wake",
            title="Eight GPUs wake with 2.3 TB of memory",
            script=L(
                novice=(
                    "Now we look under the cold plates at the eight AI chips, "
                    "arranged here in a ring. They wake together, and this is "
                    "the slowest step of the start-up, so the timeline "
                    "lingers. Each tunes its stacked memory, and when they "
                    "finish, each has 288 gigabytes ready: about 2.3 "
                    "terabytes in one box. That is enough to hold some AI "
                    "models that elsewhere must be split across two servers. "
                    "Power jumps to nearly twelve kilowatts, and all of that "
                    "heat goes into the liquid."
                ),
                standard=(
                    "Under the cold plates, the eight MI355X, drawn as a ring. "
                    "They come out of reset in lockstep and train their HBM3E, "
                    "the longest stage in the trace, so playback dwells. When "
                    "it finishes, 8 x 288 GB = 2,304 GB is online. That is "
                    "the second lesson: a 405-billion-parameter model at "
                    "16-bit precision is about 810 GB of weights, a two-node "
                    "job on eight 80 GB GPUs and a one-node job here. Draw "
                    "reaches about 11.8 kW (illustrative), all of it into the "
                    "coolant."
                ),
                expert=(
                    "8x MI355X reset, HBM3E train: max dwell, 2,304 GB "
                    "online. 405B at BF16 fits one node. ~11.8 kW "
                    "(illustrative)."
                ),
            ),
            camera=frame(*_GPUS),
            region_ids=_GPUS,
            layer_reveal=_GPU_FIELD,
            trace_cursor=4,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The eight GPUs are awake and now they need to "
                        "pass data to one another. They are drawn in a "
                        "ring, and the middle of the board is empty. How "
                        "do you think the eight are wired together?"
                    ),
                    standard=(
                        "The eight GPUs are up and the scale-up fabric "
                        "trains next. How are the eight connected to each "
                        "other?"
                    ),
                    expert=(
                        "Scale-up topology for the eight MI355X?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Through switch chips that sit between them "
                            "and pass the data along, the way the XE9680 "
                            "does it with its NVSwitch chips"
                        ),
                        standard=(
                            "Through switch chips between them, as the "
                            "XE9680 does with NVSwitch"
                        ),
                        expert=(
                            "Switched, as with NVSwitch"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "In a ring, each GPU wired only to the two "
                            "beside it, so data for a GPU on the far side "
                            "is handed along from one to the next"
                        ),
                        standard=(
                            "In a ring, each GPU linked to its two "
                            "neighbours, so distant pairs take several "
                            "hops"
                        ),
                        expert=(
                            "Ring, multi-hop for non-neighbours"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Each GPU has its own wire straight to each "
                            "of the other seven. That makes 28 links, "
                            "with no switch chip anywhere and never a GPU "
                            "in between"
                        ),
                        standard=(
                            "Each GPU is wired straight to each of the "
                            "other seven: 28 links, every pair one hop "
                            "apart, and no switch"
                        ),
                        expert=(
                            "Full mesh: 28 direct links, one hop, zero "
                            "switches"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The middle of the board is empty because there "
                        "is nothing between the GPUs. Each one has seven "
                        "Infinity Fabric links, one wired straight to "
                        "each of the others, and all 28 come up together. "
                        "So any two GPUs are one step apart and the count "
                        "of switches passed through reads zero. There is "
                        "a price. Two GPUs talking alone have just one "
                        "link between them, 153.6 GB/s, which is a "
                        "seventh of the 1,075.2 GB/s a GPU can move in "
                        "total. The wiring reaches full speed when every "
                        "GPU talks to every other at once."
                    ),
                    standard=(
                        "Where the XE9680 has an NVSwitch complex, the "
                        "XE9785L has nothing. Each MI355X has seven "
                        "Infinity Fabric links, one wired straight to "
                        "each peer, and all 28 train together, so every "
                        "pair is one hop apart and switch hops reads "
                        "zero. The trade: a pair talking alone gets one "
                        "153.6 GB/s link, a seventh of the GPU's 1,075.2 "
                        "GB/s."
                    ),
                    expert=(
                        "Seven Infinity Fabric links per GPU, 28 in all, "
                        "one hop, switch hops zero. A lone pair gets "
                        "153.6 of 1,075.2 GB/s."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Every pair one hop, and no switch",
            script=L(
                novice=(
                    "This is the most important moment in the tour. Look at "
                    "the middle of the ring: it is empty. Many eight-chip "
                    "servers put a switch there, and every message between "
                    "chips passes through it. This one has none. Each chip "
                    "has seven links, one straight to each of the other "
                    "seven, and now all 28 links come up together. Any chip "
                    "reaches any other in one step, and the switch counter "
                    "stays at zero. The price is that two chips talking alone "
                    "share just one link, about a seventh of what each can "
                    "move in total. The full speed comes when every chip "
                    "talks to every other at once, which is how AI work "
                    "mostly runs."
                ),
                standard=(
                    "This is the idea the node is built around. The centre of "
                    "the GPU field is empty: where the XE9680 has an NVSwitch "
                    "complex, the XE9785L has nothing. Each MI355X has seven "
                    "Infinity Fabric links, one wired straight to each peer, "
                    "and all 28 train together, so every pair is one hop "
                    "apart and switch hops reads zero. The trade is honest: "
                    "a pair talking alone gets one 153.6 GB/s link, a seventh "
                    "of the GPU's 1,075.2 GB/s, where a switch would give "
                    "that pair the whole port. The mesh reaches full rate "
                    "when every GPU talks to every other at once. No switch "
                    "in the box."
                ),
                expert=(
                    "Switchless IF mesh: 28 links, diameter 1, switchHops 0. "
                    "Pair = 153.6 GB/s = 1/7 of 1,075.2; full rate only on "
                    "all-to-all."
                ),
            ),
            camera=frame(*_GPUS),
            region_ids=_GPUS,
            layer_reveal=_GPU_FIELD,
            trace_cursor=5,
            duration_ms=42_000,
        ),
        TourStep(
            id="one-nic-per-gpu",
            title=L(
                standard="One NIC per GPU, past the node",
                novice="One network card (NIC) per GPU, leading outside",
            ),
            script=L(
                novice=(
                    "Now the box reaches outward. At the back, eight network "
                    "cards, called NICs, come online, one for each chip, and "
                    "connect to the switch at the top of the rack, the edge "
                    "of the data-center network. Each chip gets its own road "
                    "out, so none waits behind the others. That road is much "
                    "narrower than the links inside: counted the same way, "
                    "one network card carries about two thirds of what a "
                    "single inside link does, and about a tenth of a chip's "
                    "seven links together. Leaving the box always costs "
                    "speed."
                ),
                standard=(
                    "Now the node reaches outward. Eight 400 GbE NICs, one "
                    "dedicated to each GPU (Dell pairs this family with AMD "
                    "Pensando Pollara 400 AI NICs), train to the leaf switch, "
                    "and the NICs counter reaches eight. Each carries about "
                    "100 GB/s both ways, about two thirds of one in-box link "
                    "and about a tenth of a GPU's seven links together. The "
                    "trace shows this after the mesh to separate inside from "
                    "outside; real NICs train when their drivers load."
                ),
                expert=(
                    "8x 400 GbE, 1:1 with GPUs (Pollara 400). 100 GB/s bidir "
                    "vs 1,075.2 in-box, ~1:10.8. Order illustrative."
                ),
            ),
            camera=frame(*_NICS),
            region_ids=_NICS,
            layer_reveal=_GPU_FIELD,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="fits-in-one-box",
            title="More fits before the fabric is needed",
            script=L(
                novice=(
                    "The lid goes back on. The server passes its health "
                    "checks and joins a cluster, drawing about fourteen "
                    "kilowatts in this illustrative timeline. Look at the "
                    "counters one last time: 28 links, 2.3 terabytes of "
                    "memory, eight network cards, and zero switches between "
                    "any two chips. The ring of eight never grows when "
                    "servers are joined; beyond the box the network does "
                    "that job. What this design changes is how much fits "
                    "inside the box before the network is needed at all."
                ),
                standard=(
                    "Reassembled and in service: burn-in exercises every "
                    "GPU, all 28 links, every NIC and HBM stack, then the "
                    "node joins the scheduler at about 14 kW (illustrative). "
                    "Final counters: 28 links, 0 switch hops, 2,304 GB, 8 "
                    "NICs. The mesh is the node and does not grow in a "
                    "cluster; past the sheet metal, scale is the fabric's "
                    "job. What the switchless node changes is how much fits "
                    "inside before the fabric is needed."
                ),
                expert=(
                    "Burn-in, scheduler, ~14 kW (illustrative). 28 links, 0 "
                    "hops, 2,304 GB, 8 NICs. Mesh is node-bounded."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="xe9785l-tour",
        title="Inside an XE9785L, as it wakes",
        intro=L(
            novice=(
                "A guided walk through the server as it starts up, narrated "
                "beat by beat. Sit back and watch, or pause and click anything "
                "to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the 8-GPU node while it powers on. "
                "Watch it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated power-on walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: NodeAnatomy) -> TourResponse:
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
