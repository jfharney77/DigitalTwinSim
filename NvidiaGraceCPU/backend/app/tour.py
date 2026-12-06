"""The narrated tour of the NVIDIA Grace CPU Superchip: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera between the rack strip and the node above it, peel the
node from the parts reachable from outside down to the processor module, pin
the trace at the moments that carry the story, and narrate each one. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``memory-on-the-module``: the node is at full load,
its memory draws 32 W where DIMMs would draw 160 W for the same bandwidth,
and the DIMM slot count is zero. Every claim the scripts make is one the
engine, the anatomy or ``tests/test_engine.py`` already makes; the trace
index named in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  the rack strip, and what you reach on a node without opening it:
       drives, power supplies and the cards at the rear
    1  under the lid: the fans
    2  the module: two processors, the link between them, and their memory
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourPhoto,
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
SIGNATURE_STEP_ID = "memory-on-the-module"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="grace-lpddr5x-on-board",
        url="/photos/grace-lpddr5x-on-board-1600.webp",
        caption=(
            "A Grace processor (the blue package at the bottom, lid off) with its"
            " LPDDR5X memory soldered in rows on both sides, and no DIMM slot "
            "anywhere. This Grace is on a GB200 compute board at COMPUTEX 2024, "
            "beside two Blackwell GPUs (top); the CPU-only Superchip this twin "
            "draws pairs two such processors and has no GPU."
        ),
        credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "grace-lpddr5x-on-board": ["cpu-a", "mem-a-1", "mem-a-2"],
}

_OUTSIDE = 0
_LID_OFF = 1
_ON_THE_MODULE = 2

_CPUS = ["cpu-a", "cpu-b"]
_MEMS = ["mem-a-1", "mem-a-2", "mem-b-1", "mem-b-2"]
_MODULE = [*_CPUS, "c2c", *_MEMS]
_RACK = ["rack-feed", "rack-nodes"]


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from the region itself so a new region
    lands somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.on_module:
            layers[region.id] = _ON_THE_MODULE
        elif region.kind in {"cooling", "ghost"}:
            # The dashed outline of the other design's DIMM slots is at
            # board level, under the lid, where slots would be.
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The Grace CPU Superchip tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-rack-and-a-budget",
            title="A rack, and a limit on its power",
            script=L(
                novice=(
                    "The strip along the bottom is a rack, the cabinet "
                    "servers are bolted into, and it is empty. It comes "
                    "with a limit: the building will let it draw 20,000 "
                    "watts and no more, an illustrative figure. In a data "
                    "centre that limit, not floor space, usually decides "
                    "how many servers can run. The large drawing above is "
                    "one server seen from the top, front on the left. "
                    "This tour measures that server, fills the rack with "
                    "it, and then shows what one design choice inside it "
                    "saves and what it costs. One warning first. The "
                    "cost is shown as a repair near the end, and that "
                    "repair is a what-if this project made up. NVIDIA "
                    "says this memory never needs repair on site."
                ),
                standard=(
                    "The strip at the bottom is a rack and its power "
                    "feed, budgeted at 20,000 watts, an illustrative "
                    "figure. The rack is empty. Capacity in a data centre "
                    "is bought in watts, so the number of servers this "
                    "rack can run is the budget divided by one server's "
                    "draw. Above the strip is one node from the top, "
                    "front on the left, built on an NVIDIA Grace CPU "
                    "Superchip. The node layout is this project's "
                    "drawing; every counter reads zero. One caution "
                    "before it plays: the memory fault and module swap "
                    "near the end are the twin's what-if, not a reported "
                    "event. NVIDIA's datasheet says failed memory on "
                    "this module needs no service in the field."
                ),
                expert=(
                    "Empty rack, 20 kW budget (illustrative). One Grace "
                    "node above, top-down, layout illustrative. All zero. "
                    "The later fault and swap are a what-if; NVIDIA's "
                    "datasheet claims no field memory service."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=40_000,
        ),
        TourStep(
            id="two-processors-one-module",
            title="Two processors and their memory on one module",
            script=L(
                novice=(
                    "The lid is off and the server is switched on. In "
                    "the middle is one board carrying two processors, "
                    "one above the other, each with 72 cores. NVIDIA "
                    "calls the board the Grace CPU Superchip. The short "
                    "block between the processors is a fast link that "
                    "lets them work as one. The blocks on either side of "
                    "each processor are its memory. On most servers the "
                    "start-up software has to work out what memory "
                    "somebody fitted. Here there is nothing to work out, "
                    "because the memory was fixed to the board at the "
                    "factory. The server is idling at about 158 watts, "
                    "an illustrative figure."
                ),
                standard=(
                    "Under the lid, the main rails are up and the module "
                    "is alive: two Grace processors of 72 Arm cores "
                    "each, the NVLink chip-to-chip link between them, "
                    "and a bank of LPDDR5X memory on each side of each "
                    "processor. The outline is the module. Everything "
                    "inside it was assembled at the factory, so the "
                    "firmware has no memory population to discover. "
                    "Memory bandwidth online is 1,000 gigabytes a second, "
                    "twice NVIDIA's per-processor figure. At idle the "
                    "ledger reads 90 plus 8 plus 60, 158 watts in all "
                    "(illustrative)."
                ),
                expert=(
                    "Rails up: 2 x 72 cores, NVLink-C2C, LPDDR5X all on "
                    "one module. Idle 90 + 8 + 60 = 158 W (illustrative)."
                ),
            ),
            camera=frame(*_MODULE, pad=4.0),
            region_ids=_MODULE,
            layer_reveal=_ON_THE_MODULE,
            trace_cursor=3,
            question=TourQuestion(
                prompt=L(
                    novice="The server is about to be pushed to full effort, where it draws 600 watts in total. Its memory moves 1,000 gigabytes of data every second. How many of those 600 watts do you think the memory uses?",
                    standard="The node is about to be driven to full load, 600 W in all, with 1,000 GB/s of memory bandwidth online. How many of those watts does the memory draw?",
                    expert="Full load, 600 W, 1,000 GB/s. Memory watts?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice="About 32 W, which is roughly one watt in every twenty the server uses",
                        standard="About 32 W, roughly a twentieth of the node",
                        expert="32 W of the 600",
                    )),
                    TourChoice(text=L(
                        novice="About 160 W, which is roughly a quarter of everything the server uses",
                        standard="About 160 W, roughly a quarter of the node",
                        expert="160 W of the 600",
                    )),
                    TourChoice(text=L(
                        novice="About 300 W, half of the total, the same as the processor cores use",
                        standard="About 300 W, half the node, level with the cores",
                        expert="300 W, on par with the cores",
                    )),
                ],
                explanation=L(
                    novice="At full effort the count closes at 468 watts for the cores, 32 for the memory and 100 for the rest, 600 in all. NVIDIA states about 16 watts for up to 500 gigabytes a second of this memory, and 32 is that figure for two processors. The 160 watts belongs to the comparison server, which has the same memory speed from twenty plug-in slots, counted at the fivefold power NVIDIA claims for ordinary DDR5. That server draws 728 watts. The arithmetic is illustrative.",
                    standard="At full load the ledger closes at 468 W of cores, 32 of memory and 100 for the rest, 600 in all. NVIDIA's figure is about 16 W for up to 500 GB/s of this memory, and 32 is that for two processors. The 160 W is the counterfactual: the same bandwidth in twenty DIMM slots at the fivefold power NVIDIA claims for conventional DDR5, 728 W for the node. The arithmetic is illustrative.",
                    expert="Ledger: 468 + 32 + 100 = 600 W. NVIDIA: about 16 W per 500 GB/s, times two processors. 160 W is the DIMM counterfactual (twenty slots, fivefold power, 728 W node). Illustrative arithmetic.",
                ),
            ),
            duration_ms=32_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The memory is on the module",
            script=L(
                novice=(
                    "The server is now working flat out. NVIDIA says the "
                    "whole board, processors and memory together, draws "
                    "500 watts, and that this kind of memory moves up to "
                    "500 gigabytes a second for about 16 watts. With two "
                    "processors that is 32 watts of memory. Now take the "
                    "same server and put its memory on ordinary sticks "
                    "in slots. NVIDIA says its memory uses about a fifth "
                    "of the power of that ordinary kind, so the sticks "
                    "would draw 160 watts for the same speed. Nothing "
                    "else was changed. The counter for memory slots "
                    "reads zero, and that zero is where the saving comes "
                    "from. The one-fifth is NVIDIA's claim, and the sums "
                    "built on it are illustrative."
                ),
                standard=(
                    "At full load the ledger closes exactly: 468 watts "
                    "of cores, 32 of memory, 100 for the rest, 600 in "
                    "all. The 500 watts for the module is NVIDIA's "
                    "figure, and so is about 16 watts for up to 500 "
                    "gigabytes a second of this memory. The 32 is that "
                    "figure for two processors. Beside it is the same "
                    "node through the same model with its memory in "
                    "DIMM slots, charged at the fivefold power NVIDIA "
                    "claims for conventional DDR5: 160 watts of memory "
                    "in twenty slots, 728 for the node. Here the slot "
                    "count is zero, computed, because the memory is on "
                    "the module. The arithmetic is illustrative."
                ),
                expert=(
                    "Load: 468 + 32 + 100 = 600 W. Same model with DIMMs "
                    "at NVIDIA's 5x: 160 W memory, 728 W. dimmSlots 0, "
                    "computed. Arithmetic illustrative."
                ),
            ),
            camera=frame(*_CPUS, *_MEMS, pad=3.0),
            region_ids=[*_CPUS, *_MEMS],
            layer_reveal=_ON_THE_MODULE,
            trace_cursor=4,
            duration_ms=42_000,
            photo_id="grace-lpddr5x-on-board",
        ),
        TourStep(
            id="thirty-three-nodes",
            title="Thirty-three nodes inside the budget",
            script=L(
                novice=(
                    "Back to the rack. Servers are added until the limit "
                    "is reached. At 600 watts each, 33 of them fit, "
                    "drawing 19,800 watts: 4,752 processor cores. The "
                    "comparison rack, filled with the version that keeps "
                    "its memory on sticks at 728 watts each, stops at 27 "
                    "servers and 3,888 cores. Same limit, same "
                    "processors, six fewer servers. Count only the "
                    "memory and this rack spends 1,056 watts on it, "
                    "where the other spends 4,320. These figures are "
                    "illustrative and rest on NVIDIA's one-fifth claim."
                ),
                standard=(
                    "The rack is filled until one more node would break "
                    "the budget: 33 Grace nodes, 19,800 watts, 4,752 "
                    "cores. The counterfactual rack holds 27 of the DIMM "
                    "version, 3,888 cores, from the same feed. The whole "
                    "difference is the memory column: 1,056 watts "
                    "rack-wide here against 4,320 there. The cores are "
                    "identical in both racks, so this is narrower than "
                    "NVIDIA's claim of twice the performance per watt "
                    "against x86, which the twin does not model. Budget "
                    "and node counts are illustrative."
                ),
                expert=(
                    "33 x 600 = 19,800 W, 4,752 cores; DIMM CF 27 x 728, "
                    "3,888 cores. Memory 1,056 vs 4,320 W (illustrative)."
                ),
            ),
            camera=frame(*_RACK, pad=6.0),
            region_ids=_RACK,
            layer_reveal=_ON_THE_MODULE,
            trace_cursor=5,
            duration_ms=34_000,
        ),
        TourStep(
            id="one-more-is-refused",
            title="The thirty-fourth node does not fit",
            script=L(
                novice=(
                    "There is still empty space in the rack, so someone "
                    "offers a 34th server. It is refused. Thirty-four "
                    "servers at 600 watts is 20,400 watts, and the limit "
                    "is 20,000. Going over risks tripping a breaker and "
                    "losing the whole rack. So the count holds at 33 "
                    "with 200 watts to spare. This rule holds at every "
                    "moment of the simulation: servers times watts is "
                    "never more than the limit. The figures are "
                    "illustrative."
                ),
                standard=(
                    "A 34th node is offered and refused: 34 times 600 is "
                    "20,400 watts, over the budget, though the rack has "
                    "the space. The count stays at 33 with 200 watts of "
                    "headroom, which is not enough for anything. The "
                    "tests assert the inequality on every step, rack "
                    "watts no greater than the budget, and that the node "
                    "count is the largest that satisfies it. The figures "
                    "are illustrative."
                ),
                expert=(
                    "34 x 600 = 20,400 W > budget: refused. 33 nodes, "
                    "200 W headroom (illustrative)."
                ),
            ),
            camera=frame(*_RACK, pad=6.0),
            region_ids=_RACK,
            layer_reveal=_ON_THE_MODULE,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-module-is-the-spare-part",
            title="A memory fault takes the whole module",
            script=L(
                novice=(
                    "Now the price. One server's memory has failed in a "
                    "way its error checking cannot repair, and the "
                    "server is switched off and opened. On the "
                    "comparison server the fix is one memory stick: "
                    "unclip it, push in a new one, about twenty minutes. "
                    "Here there is no stick. The memory is fixed to the "
                    "same board as the two processors, so the whole "
                    "board is replaced: 480 gigabytes of memory and 144 "
                    "processor cores, nearly all of it healthy, for one "
                    "bad chip. Allow two hours. The times are "
                    "illustrative. NVIDIA's datasheet says this memory "
                    "is built so that it does not need repair on site, "
                    "and NVIDIA has not published a repair procedure in "
                    "what this project read. So this is a reasoned "
                    "account of the case where repair is needed anyway, "
                    "not a documented one."
                ),
                standard=(
                    "One node has logged uncorrectable memory errors and "
                    "is powered off and open. The model is asked what "
                    "must leave the node to cure one failed memory "
                    "device. With twenty slots the answer is one DIMM: "
                    "24 gigabytes, no cores, about twenty minutes. With "
                    "no slots the answer is the module: 480 gigabytes "
                    "and 144 cores, about two hours with the cooling "
                    "off and on again. This is the longest stage, and "
                    "it is the cost of the idea. The times are "
                    "illustrative, and the procedure is the twin's "
                    "reading of a co-packaged part, since NVIDIA "
                    "publishes none in the sources read. NVIDIA's "
                    "datasheet says the opposite is intended: that the "
                    "memory's provisioning and error detection "
                    "eliminate the need to service or replace failed "
                    "memory in the field. This beat is the case that "
                    "claim does not cover."
                ),
                expert=(
                    "Service unit with no slots is the module: 480 GB + "
                    "144 cores, ~120 min vs one 24 GB DIMM, ~20 min "
                    "(illustrative; procedure is the twin's reading, "
                    "and NVIDIA's datasheet says field memory service "
                    "is not needed)."
                ),
            ),
            camera=frame(*_MODULE, pad=4.0),
            region_ids=[],
            layer_reveal=_ON_THE_MODULE,
            trace_cursor=8,
            duration_ms=38_000,
        ),
        TourStep(
            id="memory-for-life",
            title="What the saving costs",
            script=L(
                novice=(
                    "The lid is back on and the rack is at 33 servers "
                    "again. One counter never moved: memory that can be "
                    "added later reads zero. The comparison server's "
                    "slots could take 4,640 gigabytes more. This "
                    "server's memory is chosen on the day it is ordered "
                    "and stays that way for life. That is the trade: "
                    "less power for memory and more servers under the "
                    "limit, for memory that cannot be added to or "
                    "repaired alone. NVIDIA's next processor, Vera, "
                    "keeps the low-power memory but puts it on small "
                    "modules that NVIDIA says can be detached and "
                    "replaced on site. NVIDIA said in March "
                    "2026 that Vera was in full production. The rack "
                    "figures in this tour are illustrative."
                ),
                standard=(
                    "The rack is back at 33 nodes and 19,800 watts. "
                    "Upgradable memory is zero, as on every step, where "
                    "the counterfactual's slots hold 4,640 gigabytes of "
                    "headroom. Both sides of the trade came from one "
                    "model: 32 watts against 160 and 33 nodes against "
                    "27, for no field upgrade and a module-sized spare "
                    "part. Grace's successor, the Vera CPU, was "
                    "announced as in full production in March 2026, and "
                    "NVIDIA's Vera page puts its LPDDR5X on SOCAMM, "
                    "detachable and field-replaceable modules, which "
                    "keeps the watts and takes back the slot. Rack "
                    "figures are illustrative."
                ),
                expert=(
                    "33 nodes, 19,800 W. Upgradable 0 vs CF 4,640 GB "
                    "(illustrative). Vera: full production March 2026 "
                    "(NVIDIA), LPDDR5X on field-replaceable SOCAMM "
                    "(NVIDIA)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=36_000,
        ),
    ]

    return Tour(
        id="grace-cpu-tour",
        title="Inside a Grace CPU Superchip node, and the rack it fills",
        intro=L(
            novice=(
                "A guided walk through one server and the rack it shares, "
                "narrated beat by beat: what building the memory onto the "
                "processor saves, and what it costs. Sit back and watch, "
                "or pause and click anything to look closer; the tour "
                "waits for you."
            ),
            standard=(
                "A narrated walk from an empty rack to a full one, through "
                "the node whose memory is on its processor module. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated Grace rack-power trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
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
