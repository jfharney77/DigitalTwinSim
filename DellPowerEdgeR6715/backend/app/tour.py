"""The narrated tour of the Dell PowerEdge R6715: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
move a camera over the server's block map, peel it from the parts every
server has (supplies, fans, drives, cards) to the processor and its 24 DIMM
slots, pin the trace at the builds that carry the story, and narrate each
one. The frontend player owns the clock; nothing here knows about time, IO
or the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``capacity-doubles-speed-drops``: all 24 slots full,
twice the capacity of the twelve-DIMM build and a lower bandwidth ceiling.
The beat before it asks the reader to predict that. Every claim the scripts
make is one the engine, the anatomy or the tests already make; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what every server has: supplies, fans, drives, boot, network, iDRAC,
       risers
    1  the processor and the 24 DIMM slots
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
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "capacity-doubles-speed-drops"

_CHASSIS = 0
_MEMORY = 1


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        region.id: _MEMORY if region.kind in {"cpu", "dimm", "mem"} else _CHASSIS
        for region in anatomy.regions
    }


def build_tour(anatomy: ServerAnatomy) -> Tour:
    """The PowerEdge R6715 tour, framed against ``anatomy``."""

    first = [r.id for r in anatomy.regions if r.kind == "dimm"]
    second = [r.id for r in anatomy.regions if r.kind == "mem"]
    slots = first + second

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    memory_field = frame("cpu", *slots)

    steps = [
        TourStep(
            id="one-socket-one-unit",
            title="One processor in one rack unit",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R6715, a server about 4.3 "
                    "centimetres tall that lives in a data center rack. We "
                    "are looking down on a map of its parts, not a "
                    "photograph. The back of the server is at the top and "
                    "the front is at the bottom. In the middle is its one "
                    "processor, and on both sides of it stand the slots "
                    "for memory sticks, 24 of them. The question this "
                    "server makes you answer is how many of those slots to "
                    "fill. No memory is installed yet."
                ),
                standard=(
                    "The PowerEdge R6715, drawn as a block map and not a "
                    "photograph, rear at the top. One AMD EPYC 9005 "
                    "processor in the centre with 24 DDR5 DIMM slots "
                    "either side of it. The question it poses is how many "
                    "slots to fill. Nothing is installed: capacity, bus "
                    "speed and bandwidth read zero."
                ),
                expert="R6715 block map: 1S EPYC 9005, 24 slots, empty.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="what-every-server-has",
            title="The parts every server has",
            script=L(
                novice=(
                    "First, the parts this server shares with most others. "
                    "Along the back are two power supplies, one at each "
                    "end, and either can run the server alone. Between "
                    "them are places for plug-in cards, the network card, "
                    "a small device the server starts up from, and a "
                    "management computer called iDRAC that lets someone "
                    "far away look after it. Below the memory is a row of "
                    "fans, and at the front are the drive bays. None of "
                    "these is what makes this server interesting."
                ),
                standard=(
                    "The rear holds two redundant supplies, one at each "
                    "end, with the PCIe Gen5 risers, the OCP network card, "
                    "the BOSS-N1 boot device and iDRAC10 between them. Up "
                    "to four dual-fan modules sit in front of the board "
                    "and the drive bays are at the front. This is the "
                    "ordinary part of the machine."
                ),
                expert="Rear: 2 PSUs, Gen5 risers, OCP, BOSS-N1, iDRAC10. Fans, front bays.",
            ),
            camera=whole_map(anatomy),
            region_ids=["psu-1", "psu-2", "pcie-risers", "ocp-nic", "boss", "idrac", "fans", "drive-bays"],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="twelve-channels-two-slots",
            title="Twelve channels, two slots on each",
            script=L(
                novice=(
                    "Now the middle of the board. The processor reaches "
                    "memory along twelve separate paths called channels. "
                    "This board puts two slots on every channel, which is "
                    "where the 24 comes from. On the map the slots stand "
                    "in pairs, and the two slots of a pair share one "
                    "channel. One slot in each pair has a white latch and "
                    "the other a black one. Dell's rule is to fill the "
                    "white ones first, so that each stick gets a channel "
                    "to itself for as long as possible."
                ),
                standard=(
                    "The processor has twelve DDR5 memory channels, A to "
                    "L, and the board puts two slots on each. The map "
                    "draws a channel as a pair: its white-tab slot and its "
                    "black-tab slot. Dell's manual maps channel A to slots "
                    "A1 and A13, and so on, and says to populate the "
                    "white-tab slots first. The map does not reproduce the "
                    "physical order of slots on the board."
                ),
                expert="12 channels x 2 slots; pairs drawn per channel (A: A1 + A13). White tabs first.",
            ),
            camera=memory_field,
            region_ids=["cpu", *slots],
            layer_reveal=_MEMORY,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-on-every-channel",
            title="Twelve DIMMs: one on every channel",
            script=L(
                novice=(
                    "Here twelve sticks of 64 gigabytes are fitted, one in "
                    "every white-latch slot. Each stick has a channel to "
                    "itself, and every channel runs at its best speed, "
                    "5,200 million transfers a second. The server has 768 "
                    "gigabytes. Each transfer carries 8 bytes, so twelve "
                    "channels can move at most 499.2 gigabytes a second. "
                    "That is the most this machine can ever move. It is a "
                    "ceiling worked out by arithmetic, not something "
                    "measured. Twelve slots are still empty."
                ),
                standard=(
                    "Twelve 64 GB RDIMMs, one per channel, in the "
                    "white-tab slots. Dell's supported memory matrix runs "
                    "every listed module at 5,200 MT/s at one DIMM per "
                    "channel. Capacity is 768 GB and the bandwidth "
                    "ceiling is 12 x 5,200 x 8 bytes, 499.2 GB/s: the "
                    "peak for this server. The ceiling is arithmetic, not "
                    "a measurement, and the module size is this twin's "
                    "choice."
                ),
                expert="12 x 64 GB, 1DPC: 768 GB, 5,200 MT/s, 499.2 GB/s ceiling (peak).",
            ),
            camera=memory_field,
            region_ids=["cpu", *first],
            layer_reveal=_MEMORY,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-thirteenth-dimm",
            title="One more DIMM is not a build Dell allows",
            script=L(
                novice=(
                    "What if you add just one more stick, in the black "
                    "slot beside the first? Dell's manual does not allow "
                    "a build of thirteen. One channel would carry two "
                    "sticks and eleven would carry one, so the channels "
                    "no longer match, and Dell says unmatched builds lose "
                    "performance. In this twin's model the whole memory "
                    "system then runs at the slower speed of its busiest "
                    "channel. That speed is the twin's reading. Dell "
                    "gives no number for a build it does not allow."
                ),
                standard=(
                    "A thirteenth DIMM in A13 puts two on channel A and "
                    "one on the other eleven. Dell's population table "
                    "does not allow 13, and its guidelines say unbalanced "
                    "configurations result in a performance loss. The "
                    "trace flags the step as unbalanced and not allowed. "
                    "Its 4,000 MT/s for the whole bus is the twin's "
                    "reading; Dell publishes no speed for this build."
                ),
                expert="13 DIMMs: not allowed, unbalanced. Bus speed shown is modelled, not Dell's.",
            ),
            camera=memory_field,
            region_ids=["slot-a1", "slot-a13"],
            layer_reveal=_MEMORY,
            trace_cursor=8,
            duration_ms=26_000,
        ),
        TourStep(
            id="sixteen-is-eight-doubled",
            title="Sixteen DIMMs: eight channels, two on each",
            script=L(
                novice=(
                    "The next build Dell allows has sixteen sticks. "
                    "Dell's list for it fills both slots of a channel "
                    "before moving to the next, so the sticks sit two to "
                    "a channel on eight channels, and four channels are "
                    "empty. The server has 1,024 gigabytes, more than "
                    "before. But two sticks sharing a channel run it at "
                    "4,000, not 5,200, and only eight channels carry "
                    "anything. At most 256 gigabytes can move each "
                    "second, about half of what twelve sticks managed."
                ),
                standard=(
                    "Dell allows 16, 20 or 24 DIMMs past twelve and lists "
                    "the slots channel by channel: A1, A13, A2, A14. Read "
                    "that way, 16 DIMMs is eight channels with two each "
                    "and four empty: 1,024 GB at 4,000 MT/s, a 256.0 GB/s "
                    "ceiling, 51% of the 12-DIMM figure. That reading of "
                    "the list is this twin's."
                ),
                expert="16 = 8 x 2DPC, 4 channels empty: 1,024 GB, 4,000 MT/s, 256.0 GB/s.",
            ),
            camera=memory_field,
            region_ids=["cpu", *[f"slot-a{n}" for n in (*range(1, 9), *range(13, 21))]],
            layer_reveal=_MEMORY,
            trace_cursor=9,
            duration_ms=28_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next, every one of the 24 slots is filled, so all twelve "
                        "channels carry two sticks. The memory will be double what "
                        "twelve sticks gave. What do you think happens to the most "
                        "that can move each second, compared with the twelve-stick "
                        "build's 499.2 gigabytes?"
                    ),
                    standard=(
                        "Next, all 24 slots are filled: twelve channels, two DIMMs "
                        "on each, double the 12-DIMM capacity. What happens to the "
                        "bandwidth ceiling, against 499.2 GB/s at twelve DIMMs?"
                    ),
                    expert="24 DIMMs, 2DPC on 12 channels. Ceiling vs 499.2 GB/s at 1DPC?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It doubles as well, because twice as many sticks can "
                            "send twice as much"
                        ),
                        standard="It doubles too: twice the DIMMs, twice the bandwidth",
                        expert="Doubles with DIMM count",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It goes back to 499.2 gigabytes a second, because all "
                            "twelve channels are in use again"
                        ),
                        standard="It returns to 499.2 GB/s: all twelve channels are populated again",
                        expert="Back to 499.2: 12 channels",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It ends up lower, at 384 gigabytes a second, because "
                            "every channel now has two sticks sharing it and runs "
                            "slower"
                        ),
                        standard=(
                            "It is lower, 384.0 GB/s: twelve channels, each at the "
                            "two-per-channel speed"
                        ),
                        expert="384.0 GB/s: 12 x 4,000 MT/s",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Sticks do not add speed. Channels do, and there are only "
                        "twelve. With 24 sticks all twelve channels are in use, "
                        "but two sticks share each one, and a shared channel runs "
                        "at 4,000 million transfers a second, not 5,200. Twelve "
                        "channels at that speed move at most 384 gigabytes a "
                        "second. The memory doubled and the speed fell by about "
                        "23 percent."
                    ),
                    standard=(
                        "Bandwidth comes from channels, not DIMMs. At 24 DIMMs all "
                        "twelve channels are populated, each at the 4,000 MT/s "
                        "Dell's matrix gives dual-rank RDIMMs at two per channel: "
                        "12 x 4,000 x 8 bytes is 384.0 GB/s, 23% under the 12-DIMM "
                        "ceiling, for twice the capacity."
                    ),
                    expert="12 x 4,000 MT/s x 8 B = 384.0 GB/s, -23% vs 1DPC, for 2x capacity.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Every slot full: twice the memory, a slower bus",
            script=L(
                novice=(
                    "Every slot is full. The server holds 1,536 gigabytes, "
                    "exactly twice what twelve sticks held. All twelve "
                    "channels are busy, and each one now runs at 4,000 "
                    "million transfers a second, because two sticks share "
                    "it. At most 384 gigabytes can move each second, where "
                    "twelve sticks could move 499.2. This is the server's "
                    "one idea: the second stick on a channel doubles the "
                    "memory and slows the channel. If your work needs the "
                    "memory, this is the right build. If it fits in half, "
                    "the extra sticks only slow it down."
                ),
                standard=(
                    "24 DIMMs, two per channel. Capacity is 1,536 GB, "
                    "double the 12-DIMM build. Every channel runs at "
                    "4,000 MT/s, the speed Dell's supported memory matrix "
                    "gives dual-rank RDIMMs at two per channel, so the "
                    "ceiling is 384.0 GB/s against 499.2 GB/s: twice the "
                    "capacity for 23% less bandwidth. With single-rank "
                    "16 GB modules the speed is 4,400 MT/s and the loss "
                    "15%. Both ceilings are arithmetic; real workloads "
                    "see less."
                ),
                expert=(
                    "24 x 64 GB, 2DPC: 1,536 GB, 4,000 MT/s, 384.0 GB/s vs "
                    "499.2. 2x capacity, -23% ceiling."
                ),
            ),
            camera=memory_field,
            region_ids=["cpu", *slots],
            layer_reveal=_MEMORY,
            trace_cursor=11,
            duration_ms=34_000,
        ),
        TourStep(
            id="the-same-capacity-from-twelve",
            title="The same capacity from twelve larger DIMMs",
            script=L(
                novice=(
                    "There is another way to the same 1,536 gigabytes: "
                    "twelve sticks that each hold 128 gigabytes, one on "
                    "every channel. Every channel is back to its best "
                    "speed and the server can move 499.2 gigabytes a "
                    "second again. It costs something else. Dell's "
                    "cooling table asks for stronger fans with sticks "
                    "this big, bigger sticks cost more for each gigabyte, "
                    "and this path ends at half of the 6 terabytes the "
                    "server can hold with every slot full."
                ),
                standard=(
                    "Twelve 128 GB RDIMMs at one per channel reach the "
                    "same 1,536 GB at 5,200 MT/s, a 499.2 GB/s ceiling. "
                    "Dell's thermal restriction matrix lists the "
                    "high-performance silver fan for 128 GB modules in "
                    "every configuration. Price is not modelled. One per "
                    "channel tops out at 3 TB; Dell's 6 TB maximum needs "
                    "two."
                ),
                expert="12 x 128 GB, 1DPC: 1,536 GB, 499.2 GB/s. HPR Silver fans; 1DPC max 3 TB.",
            ),
            camera=memory_field,
            region_ids=["cpu", "fans", *first],
            layer_reveal=_MEMORY,
            trace_cursor=12,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-choice-not-a-fault",
            title="A choice, not a fault",
            script=L(
                novice=(
                    "Step back to the whole server. Two slots on every "
                    "channel is not a trap. It is a choice the buyer "
                    "makes. Fill twelve and memory moves as fast as this "
                    "machine allows. Fill 24 and it holds twice as much "
                    "and moves a little slower. Anything between should "
                    "keep the channels matched. The speeds and the "
                    "allowed builds come from Dell's manual. The "
                    "gigabytes a second are this twin's arithmetic."
                ),
                standard=(
                    "The whole machine again. Two slots per channel is a "
                    "choice between a 5,200 MT/s bus at up to 3 TB and a "
                    "4,000 or 4,400 MT/s bus at up to 6 TB. Speeds, "
                    "allowed counts and slot order are Dell's. The "
                    "bandwidth ceilings, the reading of the 16 and 20 "
                    "DIMM builds and the speed on the 13-DIMM step are "
                    "this twin's."
                ),
                expert="1DPC: 5,200 MT/s to 3 TB. 2DPC: 4,000 or 4,400 to 6 TB. Ceilings are arithmetic.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=12,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="poweredge-r6715-tour",
        title="Inside an R6715, as its memory slots fill",
        intro=L(
            novice=(
                "A guided walk through the server as its memory slots are "
                "filled, first one stick on each path to the processor and "
                "then two, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through the R6715 from an empty board to "
                "24 DIMMs and back to twelve larger ones. Watch it play, "
                "or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated 1DPC-to-2DPC walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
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
