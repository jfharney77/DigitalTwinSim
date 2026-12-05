"""The narrated tour of an M9825 rack — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the rack drawn as a power and cooling circuit, peel
it from the shelves, manifolds and plant you can see from outside, to the
cold-plate branches, to the processors and memory on the sleds, pin the
bring-up trace at the moments that carry the story, and narrate each one.
The frontend player owns the clock; nothing here knows about time, IO or the
web (AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``every-core-paid-for``: at full load every online
core is covered by both budgets, the shelves' watts and the coolant's flow,
and the heat ledger closes exactly. Every claim the scripts make is one the
engine, the anatomy or ``tests/test_engine.py`` already makes; the trace
index named in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``RackAnatomy`` is unchanged:

    0  what you see from outside: power shelves, rack management,
       manifolds, the rear door, the coolant plant and facility water
    1  the cold-plate branches
    2  the sleds: processors, memory, I/O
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

from .anatomy import ENCLOSURES, SLEDS
from .leveling import L
from .models import RackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "every-core-paid-for"

_OUTSIDE = 0
_PLATES = 1
_SLEDS = 2

_CPUS = [f"cpu{n}-{s}-{e}" for e in ENCLOSURES for s in SLEDS for n in (1, 2)]
_MEM = [f"mem-{s}-{e}" for e in ENCLOSURES for s in SLEDS]
_BRANCHES = [f"branch-{e}" for e in ENCLOSURES]
_PLANT = ["supply-manifold", "return-manifold", "cdu", "facility-water"]


def layer_map(anatomy: RackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory", "io"}:
            layers[region.id] = _SLEDS
        elif region.kind == "coldplate":
            layers[region.id] = _PLATES
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: RackAnatomy) -> Tour:
    """The M9825 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-rack-with-no-gpus",
            title="A liquid-cooled rack with no GPUs",
            script=L(
                novice=(
                    "This is a rack of Dell PowerEdge M9825 computers. Most "
                    "liquid-cooled racks you hear about are full of graphics "
                    "chips for AI. This one has none. It is filled with "
                    "ordinary processors, very large ones, and what it "
                    "offers is cores: the independent workers inside a "
                    "processor that run programs. We are looking at the "
                    "front of the rack, drawn as its power and its "
                    "plumbing, because those two things decide how many "
                    "cores it can run. Dell announced it in May 2026 and "
                    "has not said how many of these computers fit in a "
                    "rack, so this model borrows the layout of the previous "
                    "version. Right now it is dry and dark, and cores "
                    "online reads zero."
                ),
                standard=(
                    "This is an IR7000 rack of Dell PowerEdge M9825 sleds: "
                    "liquid-cooled, two 6th Gen AMD EPYC processors per "
                    "sled, and no GPU anywhere. The number it exists for is "
                    "cores per rack. It is drawn as a power and cooling "
                    "circuit because those are the two budgets that bound "
                    "that number. Dell announced the M9825 on May 19, 2026 "
                    "with availability in the second half of 2026 and has "
                    "not published its nodes per rack; this twin assumes "
                    "the 72 its predecessor, the M7725, held. The rack is "
                    "plumbed, dry and dark."
                ),
                expert=(
                    "M9825 in IR7000: CPU-only DLC sleds, 2S Venice. "
                    "Hero number: cores per rack. 72 nodes assumed (M7725 "
                    "geometry). Dry and dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="coolant-budget",
            title="The coolant budget",
            script=L(
                novice=(
                    "The first of the two things the rack needs is cooling. "
                    "The coolant plant at the bottom fills the pipes. Liquid "
                    "climbs the pipe on the left, runs along a channel under "
                    "each row of processors, and comes back down the pipe on "
                    "the right. Then every channel is checked for leaks and "
                    "for enough flow. These processors make too much heat "
                    "in too small a space for air to cope, so a processor "
                    "with no liquid under it is not allowed to work. The "
                    "cooling is ready, but the rack still cannot run a "
                    "single core, because it has no electricity yet."
                ),
                standard=(
                    "Bring-up starts with liquid. The coolant distribution "
                    "unit fills the loop, up the supply manifold, through "
                    "the cold-plate branch under each enclosure's "
                    "processors, down the return manifold, and every branch "
                    "is checked for leaks and flow at design rate. At 120 "
                    "litres a minute the loop can carry the processor heat "
                    "of 84 nodes inside its allowed rise, more than the 72 "
                    "the rack holds. Cores supported still reads zero: it "
                    "is the least of three limits, and the shelves are off."
                ),
                expert=(
                    "Fill, verify per branch at 120 L/min: coolant covers "
                    "84 nodes. Shelves off, supported = 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_PLANT, *_BRANCHES],
            layer_reveal=_PLATES,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="watt-budget",
            title="The watt budget",
            script=L(
                novice=(
                    "The second thing is electricity. Across the top of the "
                    "rack are the power shelves. This model has five, each "
                    "able to supply 33 kilowatts, and it keeps one as a "
                    "spare, so it plans to live on four. The moment they "
                    "switch on, the cores supported counter jumps from zero "
                    "to 36,864. The rack now has both the power and the "
                    "cooling to pay for every core it has room for. Nothing "
                    "is running yet. The counter says what the rack could "
                    "afford, not what it is doing."
                ),
                standard=(
                    "The power shelves energize the busbar: five shelves of "
                    "33 kilowatts, one held in reserve, so 132 kilowatts "
                    "usable. Now both budgets exist and cores supported "
                    "leaves zero. Slots allow 72 nodes, the watts allow 88, "
                    "the coolant allows 84, and the least of the three "
                    "wins: 72 nodes, 36,864 cores. The rack as built is "
                    "sized so that neither budget says no. Cores online is "
                    "still zero."
                ),
                expert=(
                    "5 x 33 kW, N+1: 132 kW usable. Supported = "
                    "min(72, 88, 84) x 512 = 36,864. Online 0."
                ),
            ),
            camera=frame("power-shelves", "rack-mgmt", pad=4.0),
            region_ids=["power-shelves", "rack-mgmt"],
            layer_reveal=_PLATES,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="two-waves",
            title="144 sockets, in two waves",
            script=L(
                novice=(
                    "Now look inside. Each slot in the rack holds two "
                    "computers side by side, and each computer has two "
                    "processors, the large blocks you can see. They are "
                    "not all switched on together, because 72 computers "
                    "starting in the same instant would hit the power "
                    "shelves with a sudden spike. The left-hand computer in "
                    "every slot goes first, then the right-hand one. All "
                    "144 processors now have power, but cores online still "
                    "says zero. A processor with power is not yet a "
                    "processor doing work."
                ),
                standard=(
                    "On the sleds, the processors: two per sled, two sleds "
                    "per enclosure. Rack management releases them in two "
                    "waves, sled A of every enclosure and then sled B, so "
                    "the shelves never see all 72 nodes switch on at once. "
                    "All 144 sockets are now powered and drawing about 20 "
                    "kilowatts in reset. Cores online is still zero; a "
                    "core counts only when an operating system can schedule "
                    "work on it. The two-wave release is this twin's model."
                ),
                expert=(
                    "Two-wave release: socketsPowered 72 then 144, ~20 kW. "
                    "Online 0. Sequencing modeled."
                ),
            ),
            camera=frame(*_CPUS),
            region_ids=_CPUS,
            layer_reveal=_SLEDS,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="memory-training",
            title="Memory training, 72 times at once",
            script=L(
                novice=(
                    "This is the slowest part of starting up. Each computer "
                    "has to tune its memory before it can trust it. The "
                    "processor and the memory chips talk over hundreds of "
                    "very fast wires, and every wire is timed one by one, "
                    "a bit like tuning each string of a piano. A computer "
                    "with this many cores carries a lot of memory, so there "
                    "is a lot to tune. All 72 computers do it together. The "
                    "memory is cooled by air in this model, not by the "
                    "liquid channel, so its heat goes to the back door of "
                    "the rack."
                ),
                standard=(
                    "The longest stage of the trace. Every node runs its "
                    "power-on self-test and trains its DDR5 memory, tuning "
                    "the timing of every memory signal before trusting it. "
                    "Memory scales with cores, so a CPU-dense machine "
                    "spends its bring-up time here, the same stage the "
                    "R760 twin dwells on. All 72 nodes train in parallel, "
                    "so the wait is one node's and the load is 72 nodes', "
                    "about 46 kilowatts. In this model the memory sits in "
                    "the air lane, and its heat goes to the rear door."
                ),
                expert=(
                    "Max dwell: POST + DDR5 training, 72 nodes in "
                    "parallel, ~46 kW. Memory heat to air."
                ),
            ),
            camera=frame(*_MEM, *_CPUS),
            region_ids=_MEM,
            layer_reveal=_SLEDS,
            trace_cursor=6,
            duration_ms=30_000,
        ),
        TourStep(
            id="cores-online",
            title="36,864 cores online",
            script=L(
                novice=(
                    "Each computer starts its operating system, the "
                    "software that hands work to the cores, and the counter "
                    "this rack exists for finally moves: cores online goes "
                    "from zero to 36,864. That is 72 computers, two "
                    "processors each, 256 cores in every processor. Dell "
                    "says the previous model reached about 27,000 in the "
                    "same kind of rack. The 36,864 is this model's own "
                    "sum, because Dell has not published a figure. Notice "
                    "it equals cores supported: every core that is on is "
                    "one the rack can afford to run flat out."
                ),
                standard=(
                    "The operating systems boot and the hero counter moves: "
                    "cores online goes from zero to 36,864, which is 72 "
                    "nodes times two sockets times 256 cores, and equals "
                    "cores supported. Dell quotes 27,000 cores per rack for "
                    "the M7725 at the same node count with 192-core "
                    "processors. The 36,864 is this twin's arithmetic on "
                    "that geometry, not a figure Dell has published for "
                    "the M9825. The cores are idle, at about 49 kilowatts."
                ),
                expert=(
                    "Boot: coresOnline 0 to 36,864 = supported. M7725: "
                    "27K (Dell). Twin arithmetic. Idle ~49 kW."
                ),
            ),
            camera=frame(*_CPUS),
            region_ids=_CPUS,
            layer_reveal=_SLEDS,
            trace_cursor=7,
            duration_ms=30_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "All 36,864 cores are switched on and waiting. A "
                        "job is about to put every one of them to work, "
                        "and the rack will use about 108 kilowatts of "
                        "electricity, all of which turns into heat. This "
                        "rack is cooled by liquid. How much of that heat "
                        "do you think the liquid carries away?"
                    ),
                    standard=(
                        "A job is about to load every core, taking the "
                        "rack to about 108 kW. How much of that heat "
                        "leaves in the coolant?"
                    ),
                    expert=(
                        "At about 108 kW full load, what share of the heat "
                        "is in coolant?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "All of it. The rack is liquid-cooled, so "
                                "every watt of heat ends up in the liquid "
                                "and none in the air."
                            ),
                            standard=(
                                "All of it: a liquid-cooled rack puts "
                                "every watt into the coolant."
                            ),
                            expert=(
                                "All: 108 kW to coolant."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "Only a small part. Most of the heat still "
                                "leaves in air, and the liquid is there "
                                "just to help the fans."
                            ),
                            standard=(
                                "A small part: most of the heat still "
                                "leaves in air."
                            ),
                            expert=(
                                "A minority; air dominates."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "About three quarters. The heat of the "
                                "processors, 79 kilowatts, goes into the "
                                "liquid, and the other 29 kilowatts stays "
                                "in the air."
                            ),
                            standard=(
                                "About three quarters: 79 kW of processor "
                                "heat to the cold plates, 29 kW left in "
                                "air."
                            ),
                            expert=(
                                "About 73%: 79 kW liquid, 29 kW air."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "Only the processors have cold plates, the metal "
                        "blocks with liquid running through them. Their "
                        "heat, about 79 kilowatts, goes into the liquid, "
                        "and it warms the liquid by about 10 degrees, "
                        "inside the 12 that is allowed. The other 29 "
                        "kilowatts comes from parts cooled by air and is "
                        "sent to the cooling coil on the rear door. The "
                        "two add up exactly to the load: 79 plus 29. About "
                        "73 percent of this rack's heat is processor heat. "
                        "The electricity is covered too: 132 kilowatts can "
                        "be counted on, which leaves 24 to spare."
                    ),
                    standard=(
                        "At full load 79 kW of processor heat goes into "
                        "the cold plates, a rise of about 10 degrees at "
                        "120 litres a minute, inside the 12 allowed. The "
                        "other 29 kW is left in air and sent to the rear "
                        "door, and the ledger closes with no tolerance: 79 "
                        "plus 29 equals the load. About 73 percent of this "
                        "rack's heat is CPU heat. The watts are covered "
                        "too: 132 kW usable, 24 of headroom."
                    ),
                    expert=(
                        "79 kW to the cold plates (about 10 degrees at 120 "
                        "L/min, 12 allowed) plus 29 kW in air to the rear "
                        "door equals the load. About 73 percent CPU heat; "
                        "132 kW usable, 24 of headroom."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Every core paid for, twice",
            script=L(
                novice=(
                    "This is the most important moment in the tour. A big "
                    "job starts and every core goes to work. The rack "
                    "draws about 108 kilowatts in this model. Both bills "
                    "arrive together, and both are covered. The power "
                    "shelves at the top can give 132 kilowatts with one "
                    "spare, so there are 24 left over. The liquid in the "
                    "lit channels carries away 79 kilowatts of processor "
                    "heat and comes out about 10 degrees warmer, inside "
                    "its limit. The other 29 kilowatts warm the air and "
                    "leave at the back door on the right. Liquid heat plus "
                    "air heat equals the power going in, to the watt. With "
                    "one shelf fewer, or a quarter less flow, some of these "
                    "cores could not run."
                ),
                standard=(
                    "This is the idea the twin is built around. At full "
                    "load, about 108 kilowatts in this illustrative trace, "
                    "every online core is covered by both budgets. Watts: "
                    "132 kilowatts usable with a shelf in reserve, 24 of "
                    "headroom. Coolant: 79 kilowatts of processor heat at "
                    "120 litres a minute is a rise of about 10 degrees, "
                    "inside the 12 allowed. The ledger closes with no "
                    "tolerance: 79 into the cold plates plus 29 left in "
                    "air and sent to the rear door equals the load. About "
                    "73 percent of this rack's heat is CPU heat. With four "
                    "shelves the watts cover 66 nodes, and at 90 litres a "
                    "minute the coolant covers 63."
                ),
                expert=(
                    "~108 kW: headroom 24 kW (N+1), dT ~10 of 12 C. "
                    "79.2 kW plates + 28.8 kW air = IT exactly. 4 shelves: "
                    "66 nodes; 90 L/min: 63."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["power-shelves", *_BRANCHES, *_PLANT, "rear-door"],
            layer_reveal=_SLEDS,
            trace_cursor=9,
            duration_ms=42_000,
        ),
        TourStep(
            id="still-covered",
            title="Still covered",
            script=L(
                novice=(
                    "An hour later the job is still running on every core "
                    "and nothing has changed: 36,864 cores online, the "
                    "same number the rack can pay for; power still under "
                    "what the shelves supply; and the liquid heat and air "
                    "heat still adding up to the power going in. With no "
                    "graphics chips, what this rack sells is cores, and "
                    "how many you get is set by its power and its "
                    "plumbing as much as by how many computers fit. "
                    "Remember that Dell has not published how many fit; "
                    "this model borrowed that number."
                ),
                standard=(
                    "Steady at full load, every check still holds: cores "
                    "online equals cores supported, the load sits under "
                    "the shelves' N+1 capacity, and liquid plus air equals "
                    "the load. Without GPUs the product is cores, and "
                    "cores per rack is whatever the slots, the shelves and "
                    "the coolant can all carry at once. Announced May "
                    "2026, with availability in the second half of 2026 "
                    "according to Dell; the node count is assumed."
                ),
                expert=(
                    "Steady: online = supported, IT <= N+1, ledger exact. "
                    "Node count assumed; 2H 2026 (Dell)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="m9825-tour",
        title="Inside an M9825 rack, as it comes up",
        intro=L(
            novice=(
                "A guided walk through a rack of processors with no graphics "
                "chips as it starts up, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through a CPU-only, liquid-cooled rack while "
                "it comes up. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated bring-up walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: RackAnatomy) -> TourResponse:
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
