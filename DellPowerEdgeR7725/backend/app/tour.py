"""The narrated tour of the Dell PowerEdge R7725 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera over the server's block map, peel it from the parts every
server has (supplies, fans, drives, cards) to the processors and their
memory and, last, the view the operating system builds of it — three NUMA
nodes, one with no processors — pin the trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``memory-outside-the-slots``: firmware finds the CXL
cards and memory online passes what the 24 DIMM slots can hold. Every claim
the scripts make is one the engine, the anatomy or the tests already make;
each beat's ``trace_cursor`` is the step whose description says the same
thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what every server has: supplies, fans, drives, boot, network, iDRAC,
       riser slots
    1  the processors and the memory: DIMM banks, the CXL link, the cards
    2  what the operating system sees: the three NUMA nodes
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
SIGNATURE_STEP_ID = "memory-outside-the-slots"

_CHASSIS = 0
_MEMORY = 1
_OS_VIEW = 2


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "numanode":
            layers[region.id] = _OS_VIEW
        elif region.kind in {"cpu", "dimm", "cxllink", "cxlmemory"}:
            layers[region.id] = _MEMORY
        else:
            layers[region.id] = _CHASSIS
    return layers


def build_tour(anatomy: ServerAnatomy) -> Tour:
    """The PowerEdge R7725 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-server-with-every-slot-full",
            title="A server with every slot full",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R7725, a server about nine "
                    "centimetres tall that lives in a data center rack. We "
                    "are looking at a map of how its parts relate, not a "
                    "photograph. In the middle are two large processors, "
                    "each with a bank of memory sticks sitting on it. All "
                    "24 places for memory sticks are taken. On the right is "
                    "a column of slots for plug-in cards, and across the "
                    "top is how the operating system will see the memory. "
                    "The question this server answers is what to do when "
                    "you need more memory and there is no empty place left "
                    "to put it. It is switched off."
                ),
                standard=(
                    "The PowerEdge R7725, drawn as a block map and not a "
                    "photograph. Two AMD EPYC 9005 processors, each with "
                    "its twelve DDR5 DIMM slots drawn directly on it: 24 "
                    "slots, all full, 6 TB. On the right, the PCIe riser "
                    "column, reached across a strip marked CXL link. "
                    "Across the top, the NUMA nodes the operating system "
                    "will build. The question: where does more memory go "
                    "when every slot is taken? The server is dark."
                ),
                expert=(
                    "R7725 block map: 2x EPYC 9005, 24 slots full (6 TB), "
                    "riser column behind the CXL link, NUMA bands on top. "
                    "Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="standby-first",
            title="Standby power, and the manager wakes",
            script=L(
                novice=(
                    "The power cords go in. Only a trickle of electricity "
                    "flows at first, enough to start one small computer "
                    "inside the server called iDRAC. It is the manager: it "
                    "lets a person far away check on the server and switch "
                    "it on. It wakes before anything else and takes a list "
                    "of every part, including the memory cards we are "
                    "about to meet. The two power supplies along the "
                    "bottom back each other up, so the server keeps "
                    "running if one fails."
                ),
                standard=(
                    "AC reaches the two redundant supplies and the standby "
                    "rail comes up. iDRAC10, the management controller, "
                    "boots on its own before the host and inventories the "
                    "hardware, CXL cards included. The processors and all "
                    "the memory are still unpowered, so memory online "
                    "reads zero."
                ),
                expert="Standby rail, iDRAC10 up, host dark. Memory online 0.",
            ),
            camera=frame("psus", "idrac", "e3s-nvme"),
            region_ids=["psus", "idrac"],
            layer_reveal=_CHASSIS,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="twenty-four-slots",
            title="Twenty-four slots, and no twenty-fifth",
            script=L(
                novice=(
                    "The server is switched on, and the first long job is "
                    "testing the memory. Look at how the memory is drawn: "
                    "each bank sits right on its processor, touching it. "
                    "That is the point of these slots. They are the "
                    "shortest, fastest path to memory a processor has. "
                    "Each processor has twelve lanes for memory and each "
                    "lane takes one stick, so twelve and twelve is all "
                    "there is. With the biggest sticks, that comes to "
                    "6,144 gigabytes. The processors can have 384 cores "
                    "between them, and all of them share these 24 sticks."
                ),
                standard=(
                    "Power-on self-test trains the DIMMs. Each EPYC 9005 "
                    "has twelve DDR5 channels and the board gives each "
                    "channel one slot, so the banks are drawn directly on "
                    "their processors with nothing between: the shortest "
                    "path to memory there is. At 256 GB a slot, the "
                    "largest module Dell lists, memory online reaches "
                    "6,144 GB and stops. Up to 384 cores share those 24 "
                    "slots. Dell requires this fully populated state "
                    "before any CXL memory is allowed."
                ),
                expert=(
                    "POST: 24 channels at 1DPC trained, 6,144 GB, the "
                    "RDIMM ceiling. Fully populated native DIMMs are a "
                    "precondition for CXL."
                ),
            ),
            camera=frame("dimms-cpu1", "dimms-cpu2", "epyc-cpu1", "epyc-cpu2"),
            region_ids=["dimms-cpu1", "dimms-cpu2", "epyc-cpu1", "epyc-cpu2"],
            layer_reveal=_MEMORY,
            trace_cursor=2,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "All 24 memory slots beside the processors are full, and "
                        "the memory counter has stopped at 6,144 gigabytes. Next "
                        "the startup program will look at the plug-in cards on the "
                        "right of the map. What do you think happens to the memory "
                        "counter?"
                    ),
                    standard=(
                        "Memory online stands at 6,144 GB with all 24 slots full. "
                        "Firmware is about to enumerate the riser slots. What "
                        "happens to memory online?"
                    ),
                    expert=(
                        "24 of 24 slots, 6,144 GB online. After riser enumeration?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It stays at 6,144 gigabytes. Every memory lane the "
                            "processors have is already in use, so there is nowhere to "
                            "put more"
                        ),
                        standard=(
                            "It stays at 6,144 GB: every memory channel is already in "
                            "use"
                        ),
                        expert=(
                            "Unchanged: channels exhausted"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It goes up, because each plug-in card gives its processor "
                            "one more memory lane and one more slot"
                        ),
                        standard=(
                            "It rises, because each card adds a memory channel and a "
                            "slot to its processor"
                        ),
                        expert=(
                            "Rises: cards add DDR5 channels"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It goes up to 8,192 gigabytes. The cards carry memory of "
                            "their own, and no memory lane or slot is added beside the "
                            "processors"
                        ),
                        standard=(
                            "It steps to 8,192 GB on cards in the riser slots, with no "
                            "new channel and no new slot"
                        ),
                        expert=(
                            "8,192 GB via riser cards; no new channel"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The startup program finds four cards that carry memory. "
                        "Each has four more memory sticks on it, and connects "
                        "through a link called CXL that lets a processor use "
                        "memory on a card as its own. The counter climbs from "
                        "6,144 to 8,192 gigabytes, more than the 24 slots can "
                        "hold. Nothing was added beside the processors. The price "
                        "is that everything reaching this memory has to cross the "
                        "link."
                    ),
                    standard=(
                        "Firmware finds four Dell CXL Memory Expansion Add-In "
                        "Cards, each with four 128 GB RDIMMs behind a CXL "
                        "controller. Memory online steps from 6,144 GB to 8,192 "
                        "GB, past the DIMM ceiling, with no new channel and no new "
                        "slot on the board. The cost is already visible: every "
                        "access to that memory will cross a link."
                    ),
                    expert=(
                        "4x CXL Type 3 AIC, 4x 128 GB each: 6,144 to 8,192 GB, "
                        "above the slot ceiling, no new channel. Every access "
                        "crosses the link."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Memory outside the slots",
            script=L(
                novice=(
                    "This is the moment the server exists for. The startup "
                    "program looks at the plug-in cards on the right, "
                    "where you would expect network cards, and finds four "
                    "cards that carry memory. Each has four more memory "
                    "sticks on it and connects through a link called CXL, "
                    "which lets a processor use memory on a card as its "
                    "own. The memory counter climbs from 6,144 to 8,192 "
                    "gigabytes. Nothing was added beside the processors. "
                    "The extra memory is somewhere else, on the far side "
                    "of that strip in the drawing. Remember the strip. "
                    "Everything that reaches this memory has to cross it, "
                    "and that makes this memory slower than the memory "
                    "beside the processors."
                ),
                standard=(
                    "The signature moment. Firmware enumerates the riser "
                    "slots and finds four Dell CXL Memory Expansion "
                    "Add-In Cards: CXL Type 3 devices, each a PCIe card "
                    "with four 128 GB RDIMMs behind a CXL controller. "
                    "Memory online steps from 6,144 GB to 8,192 GB, past "
                    "what the 24 slots can hold, with no new slot and no "
                    "new memory channel. The drawing shows where the cost "
                    "is: the cards sit in the riser column, and the CXL "
                    "link lies between them and both processors. Dell "
                    "runs the cards' DIMMs at 4,400 MT/s and quotes idle "
                    "CXL latency of up to 300 ns."
                ),
                expert=(
                    "CXL enumeration: 4x Type 3 AIC, 4x 128 GB each. "
                    "6,144 -> 8,192 GB online, above the 6 TB slot "
                    "ceiling. 4,400 MT/s, up to 300 ns idle (Dell)."
                ),
            ),
            camera=frame("cxl-cards", "cxl-link", "pcie-slots", "dimms-cpu2", "epyc-cpu2"),
            region_ids=["cxl-cards", "cxl-link", "dimms-cpu2"],
            layer_reveal=_MEMORY,
            trace_cursor=3,
            duration_ms=36_000,
        ),
        TourStep(
            id="a-node-with-no-processors",
            title="A node with no processors",
            script=L(
                novice=(
                    "The operating system starts and draws its own picture "
                    "of the memory, the three bands across the top. It "
                    "sorts memory into neighbourhoods by which processor "
                    "is closest. Two of the bands sit over a processor and "
                    "its memory sticks, as on any server like this. The "
                    "third sits over the memory cards and over no "
                    "processor at all. To programs it is just more memory, "
                    "a little further away. That is why nobody has to "
                    "rewrite a program to use it: programs ask the "
                    "operating system for memory, and it decides where "
                    "the memory comes from."
                ),
                standard=(
                    "The OS boots and builds three NUMA nodes from the "
                    "firmware tables. Nodes 0 and 1 are a processor with "
                    "3,072 GB of DIMMs each. Node 2 has 2,048 GB and no "
                    "processors: the CXL memory, brought online as "
                    "ordinary system memory. Because the kernel's "
                    "allocator can hand out its pages like any others, "
                    "the application changes counter stays at zero. The "
                    "kernel also ranks node 2 as a slower tier, which is "
                    "what lets it sort pages later. This follows Linux's "
                    "documentation and the card's separate-memory mode."
                ),
                expert=(
                    "3 NUMA nodes; node 2 CPU-less, 2,048 GB, lower tier. "
                    "System RAM via dax/kmem, so zero application change."
                ),
            ),
            camera=frame("numa-node-0", "numa-node-1", "numa-node-2", "cxl-cards", "dimms-cpu1"),
            region_ids=["numa-node-0", "numa-node-1", "numa-node-2", "cxl-cards"],
            layer_reveal=_OS_VIEW,
            trace_cursor=4,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-spill",
            title="The slots fill, and the rest spills",
            script=L(
                novice=(
                    "A database loads 7,200 gigabytes of data into memory, "
                    "more than the sticks beside the processors can hold. "
                    "The nearest memory fills first. Then the last 1,200 "
                    "gigabytes go onto the cards, and the dashed lines "
                    "show the path they are reached by. Nothing was pushed "
                    "out to the drives and the database carries on "
                    "unaware. But the data that landed on the cards is "
                    "there because it arrived last, not because it is "
                    "rarely used. A third of it is data the database "
                    "reads all the time, and each of those reads now "
                    "takes the slow road."
                ),
                standard=(
                    "A 7,200 GB workload (illustrative) loads. Linux "
                    "allocates locally first, so the DIMM nodes fill to "
                    "6,000 GB before node 2 holds a page. The last "
                    "1,200 GB falls back to the CXL node: everything is "
                    "resident and nothing is swapped. The placement is "
                    "heat-blind, though. A third of what spilled, 400 GB, "
                    "is hot, so about 17% of accesses cross the link and "
                    "the mean access latency in the twin's model is about "
                    "133 ns against 100 ns."
                ),
                expert=(
                    "First-touch fills DIMMs, 1,200 GB spills to node 2, "
                    "400 GB of it hot. 16.7% CXL access, 133 ns. No swap."
                ),
            ),
            camera=frame("dimms-cpu1", "dimms-cpu2", "cxl-cards", "cxl-link", "numa-node-2"),
            region_ids=["dimms-cpu1", "dimms-cpu2", "cxl-cards", "cxl-link", "numa-node-2"],
            layer_reveal=_OS_VIEW,
            trace_cursor=6,
            duration_ms=32_000,
        ),
        TourStep(
            id="sorting-hot-from-cold",
            title="Placement decides speed, not fit",
            script=L(
                novice=(
                    "Now the slow, patient part. The operating system "
                    "watches which data is read often and which is hardly "
                    "touched. Busy data on the cards is moved back beside "
                    "the processors, and quiet data is moved out to the "
                    "cards to make room. Eight hundred gigabytes change "
                    "places, and nothing is lost on the way. The cards "
                    "hold exactly as much as before. What changed is "
                    "which data they hold, and the database speeds back "
                    "up to nearly full pace. This is the honest cost of "
                    "memory on a card: it is slower, so someone has to "
                    "decide what goes there, and deciding takes time."
                ),
                standard=(
                    "The longest stage, and the honest cost. The kernel "
                    "demotes cold pages from the full DIMM nodes to node 2 "
                    "and promotes pages it observes to be hot back from "
                    "node 2: 400 GB each way, 800 GB migrated, each page "
                    "copied and remapped. The split is still 6,000 GB and "
                    "1,200 GB. The hot set in CXL memory is now zero, "
                    "accesses crossing the link fall from 16.7% to 2.5%, "
                    "and the mean returns to about 105 ns. Placement "
                    "decided the speed and never the fit, the same trade "
                    "the Pro Max GB300 twin makes between HBM and "
                    "LPDDR5X."
                ),
                expert=(
                    "Demote + promote: 800 GB migrated, hot-in-CXL 400 -> "
                    "0, 133 -> 105 ns, split unchanged. Max dwell."
                ),
            ),
            camera=frame("dimms-cpu1", "dimms-cpu2", "epyc-cpu1", "epyc-cpu2", "cxl-cards", "cxl-link"),
            region_ids=["dimms-cpu1", "dimms-cpu2", "epyc-cpu1", "epyc-cpu2", "cxl-cards", "cxl-link"],
            layer_reveal=_OS_VIEW,
            trace_cursor=7,
            duration_ms=34_000,
        ),
        TourStep(
            id="settled",
            title="Settled, and still zero",
            script=L(
                novice=(
                    "Hours later everything has settled. The busy data is "
                    "in the memory beside the processors, the quiet data "
                    "is on the cards, and none of it ever went out to the "
                    "drives. The database is the same program it always "
                    "was; the count of changes made to it is zero. It "
                    "runs a few percent slower than it would if all of "
                    "its data could sit beside the processors. That was "
                    "never on offer, because the places for memory ran "
                    "out at 6,144 gigabytes."
                ),
                standard=(
                    "Steady state: 7,200 GB resident on a server whose "
                    "slots hold 6,144 GB. Hot pages in DIMMs, 1,200 GB of "
                    "cold pages behind the CXL link, zero swapped, zero "
                    "application changes on every step. The price is "
                    "about 105 ns against 100 ns in the twin's model, the "
                    "time spent sorting, and four riser slots. The "
                    "latency and workload figures are illustrative; the "
                    "slot counts, capacities and the 300 ns bound are "
                    "Dell's."
                ),
                expert=(
                    "Steady: 7,200 GB on a 6 TB board, 2.5% CXL access, "
                    "105 ns, 0 changes, 0 swap."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=8,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="poweredge-r7725-tour",
        title="Inside an R7725, as its memory outgrows its slots",
        intro=L(
            novice=(
                "A guided walk through the server as it starts up, finds "
                "memory on plug-in cards, and runs a database too big for "
                "its memory sockets, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through the R7725 from power-on to a "
                "tiered workload larger than its DIMM slots. Watch it "
                "play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated power-on-to-tiered walk-through. Pause to explore; resume restores framing.",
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
