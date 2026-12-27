"""The narrated tour of the PowerEdge R860 feed trace: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that open the server down to its four sockets, come back out to the two power
supplies, and pull one of them at two voltages. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``redundancy-lost-at-the-wall``: the full build, on the
same two 2,400 W supplies, moves to a 100 to 120 V feed, where each supply
gives 1,400 W and one alone can no longer carry it. The beat before it asks
the reader to predict that. Every claim the scripts make is one the engine,
the anatomy or ``tests/test_engine.py`` already makes; the trace index named
in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what can be reached from outside: the drive bay, the PCIe and network
       slots, the management controller, the boot module, the two power
       supplies and the two feeds
    1  under the lid: the fans
    2  the processors and their memory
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
from .models import NodeAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "redundancy-lost-at-the-wall"

_OUTSIDE = 0
_LID_OFF = 1
_SILICON = 2

_CPUS = [f"cpu-{i}" for i in range(1, 5)]
_FIRST_BANKS = [f"dimm-{i}a" for i in range(1, 5)]
_BANKS = [f"dimm-{i}{b}" for i in range(1, 5) for b in "ab"]
_PSUS = ["psu-1", "psu-2"]
_FEEDS = ["feed-1", "feed-2"]
_SURVIVOR = ["psu-1", "feed-1"]


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _SILICON
        elif region.kind == "cooling":
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The R860 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    boards = frame(*_CPUS, *_BANKS)
    power = frame(*_PSUS, *_FEEDS)

    steps = [
        TourStep(
            id="two-supplies-one-box",
            title="Two supplies, one box",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R860, seen from above with "
                    "the front at the left. It holds four processors in a "
                    "case about 87 millimetres high. Dell's taller server "
                    "with the same processors, the R960, has room for four "
                    "power supplies. This one has room for two, over on "
                    "the right, each plugged into its own wall feed. Two "
                    "are fitted so that one can fail and the server keeps "
                    "going. With only two, the one that is left has to "
                    "power everything by itself. Can it?"
                ),
                standard=(
                    "The Dell PowerEdge R860: four 4th Generation Intel "
                    "Xeon Scalable sockets and 64 DDR5 slots in 2U. The 4U "
                    "R960 holds the same on four power supplies; this "
                    "chassis takes two, drawn at the right with the feed "
                    "each one plugs into. Two supplies make 1+1 "
                    "redundancy, which holds only if either one can carry "
                    "the whole build. AC is applied and only iDRAC is awake."
                ),
                expert=(
                    "R860: 2U, 4S, 64 DIMMs, two PSU bays against the "
                    "R960's four. 1+1 needs build <= one supply. Standby."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="four-sockets-in-two-u",
            title="Four processors, on two boards",
            script=L(
                novice=(
                    "With the lid and fans out of the way, here are the "
                    "four processors, each with memory on both sides. Two "
                    "sit on the main board and two on a second board "
                    "stacked above it; the picture spreads them out so you "
                    "can see all four. This is the light build: smaller "
                    "processors, and only the first bank of memory beside "
                    "each one filled. The processors use more power than "
                    "everything else in the server, and Intel publishes "
                    "how much: 185 watts each here, 740 for four."
                ),
                standard=(
                    "Four sockets come out of reset, two on the system "
                    "board and two on a board fitted above it. This is the "
                    "light build: four 24-core Xeon Gold 6418H processors "
                    "and 32 DIMMs, one per channel. Processor watts are "
                    "the only sourced watts in the build: 185 W of TDP "
                    "each, 740 W for four. Memory, drives, cards, fans and "
                    "the board are the twin's estimates, 486 W."
                ),
                expert=(
                    "4 x 6418H (185 W TDP) and 32 RDIMMs at 1DPC. 740 W "
                    "sourced, 486 W estimated. Two sockets per board."
                ),
            ),
            camera=boards,
            region_ids=[*_CPUS, *_FIRST_BANKS],
            layer_reveal=_SILICON,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-supply-is-enough",
            title="One supply pulled, and nothing stops",
            script=L(
                novice=(
                    "Back at the power supplies. The light build needs "
                    "1,226 watts, and each supply can give 1,400. One has "
                    "just been pulled out, and its side of the picture has "
                    "gone dark. The other now carries all 1,226 watts and "
                    "still has 174 to spare, so the server keeps running. "
                    "That is what the second supply is for."
                ),
                standard=(
                    "The light build's planning figure is 1,226 W, on two "
                    "1,400 W supplies and a 200 to 240 V feed. Supply 2 is "
                    "pulled. Supply 1 carries the whole build at 87.6% of "
                    "its rating, 174 W spare. 1+1 works as intended: the "
                    "survivor is bigger than the build."
                ),
                expert=(
                    "PSU 2 out, high line: 1,226 of 1,400 W on the "
                    "survivor, 174 W spare. 1+1 holds."
                ),
            ),
            camera=power,
            region_ids=_SURVIVOR,
            layer_reveal=_SILICON,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="built-out-to-the-full",
            title="The full build needs a bigger supply",
            script=L(
                novice=(
                    "Now the server is filled up: four 60-core processors "
                    "and all 64 memory slots. The processors alone are "
                    "1,400 watts by Intel's figure. The twin estimates 888 "
                    "for everything else, which makes 2,288. Only two of "
                    "the five power supplies Dell offers can carry that "
                    "alone. This build uses two 2,400 watt ones, sharing "
                    "the work at 1,144 each."
                ),
                standard=(
                    "The full build: four 350 W Xeon Platinum 8490H "
                    "processors and 64 DIMMs. 1,400 W of TDP and 888 W of "
                    "estimates make 2,288 W. Of Dell's five supplies only "
                    "the 2,400 W and 2,800 W can carry that alone, so the "
                    "server now has two 2,400 W units, each at 1,144 W. "
                    "The headroom on one is 112 W, and estimates 13% too "
                    "low would use it up."
                ),
                expert=(
                    "4 x 8490H, 64 RDIMMs: 2,288 W (1,400 sourced, 888 "
                    "estimated) on 2 x 2,400 W. Headroom 112 W."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_CPUS, *_BANKS, *_PSUS],
            layer_reveal=_SILICON,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="pulled-at-high-voltage",
            title="Pulled at 200 to 240 V: it holds",
            script=L(
                novice=(
                    "The same test again. One supply is pulled, and the "
                    "other takes all 2,288 watts. It is rated for 2,400, "
                    "so it is working hard, with 112 watts left. The "
                    "server stays up. Remember that this is happening on "
                    "200 to 240 volt mains, the kind a data centre has."
                ),
                standard=(
                    "Supply 2 is pulled with the full build running on a "
                    "200 to 240 V feed. Supply 1 carries 2,288 W, 95.3% of "
                    "its 2,400 W, with 112 W spare. The margin is thin and "
                    "1+1 still holds. Next, the same server and the same "
                    "supplies move to a 100 to 120 V feed."
                ),
                expert=(
                    "PSU 2 out, high line: 2,288 of 2,400 W, 112 W spare. "
                    "Next: the same build at 100-120 V."
                ),
            ),
            camera=power,
            region_ids=_SURVIVOR,
            layer_reveal=_SILICON,
            trace_cursor=5,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The server, its parts and its two 2,400 watt "
                        "supplies now move to a room with ordinary 120 "
                        "volt mains. Both supplies are plugged in and "
                        "working. What changes?"
                    ),
                    standard=(
                        "The same build on the same two 2,400 W supplies "
                        "moves to a 100 to 120 V feed. What happens?"
                    ),
                    expert="Same build, same 2 x 2,400 W, 100-120 V feed: result?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Nothing. A 2,400 watt supply gives 2,400 "
                            "watts wherever you plug it in."
                        ),
                        standard="Nothing: a 2,400 W supply gives 2,400 W on any feed it accepts.",
                        expert="No change: 2,400 W at any line.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The server still runs on both supplies, but "
                            "one supply alone can no longer carry it."
                        ),
                        standard="It runs on two supplies, and one alone can no longer carry it.",
                        expert="Runs on two; one alone can no longer carry it.",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "The server switches off straight away, "
                            "because the two supplies together are too weak."
                        ),
                        standard="It cannot run at all: the pair gives less than the build needs.",
                        expert="Down at once: pair < build.",
                    )),
                ],
                explanation=L(
                    novice=(
                        "On 120 volt mains a 2,400 watt supply gives only "
                        "1,400 watts. Two of them still add up to 2,800, "
                        "which is enough for 2,288, so the server runs "
                        "normally. But if one fails, the other has 1,400 "
                        "to offer, and one alone can no longer carry it. "
                        "The protection is gone and nothing shows it."
                    ),
                    standard=(
                        "Dell rates the 2,400 W supply at 1,400 W on 100 "
                        "to 120 V. The pair gives 2,800 W, so the 2,288 W "
                        "build runs; one supply is 888 W short, so one "
                        "alone can no longer carry it."
                    ),
                    expert=(
                        "Low line: 1,400 W each. Pair 2,800 >= 2,288; one "
                        "alone can no longer carry it (-888 W)."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The same build, on a lower voltage",
            script=L(
                novice=(
                    "Nothing inside the server has changed. Only the wall "
                    "has. On ordinary 120 volt mains, Dell rates each of "
                    "these supplies at 1,400 watts, not 2,400. Together "
                    "they give 2,800, so the server runs and looks "
                    "perfectly healthy. But one supply by itself is now "
                    "888 watts short of the 2,288 the server needs. The "
                    "protection is gone. And 1,400 is the most any supply "
                    "Dell sells for this server can give on that mains. "
                    "The four processors use all of it on their own."
                ),
                standard=(
                    "The same build on the same supplies, on a 100 to 120 "
                    "V feed. Dell rates the 2,400 W supply at 1,400 W "
                    "here. The pair offers 2,800 W and carries 2,288 W, so "
                    "the server runs and nothing looks wrong. One supply "
                    "is 888 W short, so 1+1 is gone. No other supply on "
                    "Dell's list restores it: 1,400 W is the largest "
                    "low-line rating, the 1,800 W and 2,800 W units are "
                    "not rated at this voltage, and four 350 W processors "
                    "are 1,400 W by themselves."
                ),
                expert=(
                    "Low line: 2,400 W unit gives 1,400 W. 2,288 W runs on "
                    "two, fails on one by 888 W. No listed supply does "
                    "better; TDP alone is 1,400 W."
                ),
            ),
            camera=power,
            region_ids=[*_PSUS, *_FEEDS],
            layer_reveal=_SILICON,
            trace_cursor=6,
            duration_ms=34_000,
        ),
        TourStep(
            id="the-gap-nobody-supplies",
            title="Pulled at 100 to 120 V: 888 W short",
            script=L(
                novice=(
                    "Pull a supply here, and the one that is left gives "
                    "its 1,400 watts to a server asking for 2,288. The "
                    "missing 888 watts have to come off somewhere. Dell's "
                    "guide says the server's performance may be reduced "
                    "when a supply fails. It does not say by how much, so "
                    "this twin stops at the size of the gap and does not "
                    "guess what the server does about it."
                ),
                standard=(
                    "Supply 2 is pulled on the 100 to 120 V feed. Supply 1 "
                    "gives 1,400 W against 2,288 W: nothing spare, 888 W "
                    "short. Dell's technical guide says only that system "
                    "performance may be reduced after a supply failure. It "
                    "also lists a 2,380 W peak for this supply without "
                    "saying how long it lasts. The twin shows the gap and "
                    "does not model the server's response."
                ),
                expert=(
                    "PSU 2 out, low line: 1,400 of 2,288 W, 888 W short. "
                    "Dell: performance \"may be reduced\". 2,380 W peak, "
                    "duration unpublished. Response not modelled."
                ),
            ),
            camera=power,
            region_ids=_SURVIVOR,
            layer_reveal=_SILICON,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="check-the-wall-first",
            title="Check the feed before the order",
            script=L(
                novice=(
                    "Back on 200 to 240 volts with both supplies in, the "
                    "server is protected again. Its parts never changed. "
                    "So when someone asks whether this server can survive "
                    "losing a power supply, there are two questions to "
                    "answer: what is in it, and what voltage is in the "
                    "room. Remember too that only the processors' watts "
                    "were published figures. The rest were estimates, and "
                    "the table under the map shows how far each could be "
                    "wrong before the answer changes."
                ),
                standard=(
                    "Both supplies back on 200 to 240 V: 2,400 W each, 112 "
                    "W of headroom on one, 1+1 restored. The parts never "
                    "changed; the feed's voltage took the redundancy away "
                    "and gave it back. A light build on 2,400 W supplies "
                    "does stay 1+1 at 100 to 120 V. The table under the "
                    "map lists every build, supply and voltage, with how "
                    "far the estimated watts could move before each "
                    "verdict flips."
                ),
                expert=(
                    "High line again: 1+1 at 112 W headroom. Light build "
                    "on 2,400 W units holds at low line too. Flip scales "
                    "in the table."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="r860-tour",
        title="Two supplies and the voltage in the wall",
        intro=L(
            novice=(
                "A guided walk around a four-processor server with two "
                "power supplies, pulling one of them out on two kinds of "
                "mains to see whether the other is enough. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through the R860's feed trace. Watch it "
                "play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated R860 1+1 check by feed voltage. Pause to explore; resume restores framing.",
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
