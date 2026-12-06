"""The narrated tour of the PowerEdge R960 placement trace: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that open the server down to its four sockets and their memory, pin the
placement trace at the moments that carry the story, and narrate each one.
The frontend player owns the clock; nothing here knows about time, IO or the
web (AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``most-of-it-is-remote``: with the database's pages
striped over all four sockets, one access in four is local, and the other
three cross a socket link. The beat before it asks the reader to predict that
share. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat is
the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what the chassis shows from its front and rear faces: the drive bay,
       the PCIe slots, the network card slots, the management controller, the
       boot module and the power supplies
    1  under the lid: the fans
    2  the processors, their memory and the links between them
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
SIGNATURE_STEP_ID = "most-of-it-is-remote"

_OUTSIDE = 0
_LID_OFF = 1
_SILICON = 2

_CPUS = [f"cpu-{i}" for i in range(1, 5)]
_BANKS = [f"dimm-{i}{b}" for i in range(1, 5) for b in "ab"]
_LINKS = "socket-links"
_NODE_ONE = ["cpu-1", "dimm-1a", "dimm-1b"]
_THREE_NODES = [r for i in (1, 2, 3) for r in (f"cpu-{i}", f"dimm-{i}a", f"dimm-{i}b")]


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory", "interconnect"}:
            layers[region.id] = _SILICON
        elif region.kind == "cooling":
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The R960 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    boards = frame(*_CPUS, *_BANKS, _LINKS)

    steps = [
        TourStep(
            id="four-sockets-one-box",
            title="Four processors in one chassis",
            script=L(
                novice=(
                    "This is the Dell PowerEdge R960, seen from above with "
                    "the lid off and the front at the left. Most servers "
                    "have one or two processors. This one has four, and it "
                    "is built that way for one reason: to hold a very "
                    "large amount of memory in a single computer. It takes "
                    "64 memory modules, 16 terabytes in all. Right now it "
                    "is plugged in but not started. Only the power "
                    "supplies and the small management computer at the "
                    "back are awake, and none of the memory is usable yet."
                ),
                standard=(
                    "The Dell PowerEdge R960: a 4U rack server with four "
                    "4th Generation Intel Xeon Scalable processors, up to "
                    "60 cores each, and 64 DDR5 slots for up to 16 TB. It "
                    "is a scale-up machine, bought for one address space "
                    "larger than a two-socket server can hold. AC is "
                    "applied and only iDRAC is awake: 16 TB installed, "
                    "none online. Dell sells it through its sales team "
                    "and shows no price."
                ),
                expert=(
                    "R960: 4U, 4S 4th Gen Xeon SP, up to 240 cores, 64 "
                    "DDR5 slots, 16 TB. Standby: iDRAC up, 0 TB online."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="sixty-four-dimms-train",
            title="Sixty-four DIMMs, sixteen to a processor",
            script=L(
                novice=(
                    "Under the lid are the four processors, and beside "
                    "each one its own memory: two banks of eight slots, "
                    "16 modules, 4 terabytes. Before any of it can be "
                    "used, each processor has to test and tune every one "
                    "of its modules. That is called memory training, and "
                    "with 64 modules it is the longest wait in starting "
                    "this server. Dell does not publish how long it "
                    "takes, so the twin does not say. When it is done, "
                    "all 16 terabytes are online."
                ),
                standard=(
                    "Each processor trains its own 16 DIMMs: eight DDR5 "
                    "channels, two DIMMs per channel. It is the longest "
                    "stage of the trace, and the twin gives it the "
                    "longest dwell and no number, because Dell publishes "
                    "none. Filling both slots on a channel has a "
                    "published cost: Intel rates the processor at 4800 "
                    "MT/s with one DIMM per channel and 4400 with two. "
                    "At 4400 a socket's channels carry at most 8 x 4400 "
                    "x 8 bytes = 281.6 GB/s."
                ),
                expert=(
                    "64 DIMMs trained, 16 per socket, 8 channels at "
                    "2DPC, 4400 MT/s: 281.6 GB/s per socket bus rate. "
                    "Longest stage; duration unpublished."
                ),
            ),
            camera=boards,
            region_ids=[*_CPUS, *_BANKS],
            layer_reveal=_SILICON,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-memory-four-nodes",
            title="One memory image, four places",
            script=L(
                novice=(
                    "The operating system now sees one computer with 16 "
                    "terabytes of memory, and a program can use any of "
                    "it. But look at what is lit: processor 1 and the 4 "
                    "terabytes plugged in beside it. That memory is "
                    "close, and processor 1 reaches it directly. The "
                    "other 12 terabytes belong to the other three "
                    "processors. To use it, processor 1 has to ask one "
                    "of them, over the links in the middle of the map. "
                    "So for any core in this server, a quarter of the "
                    "memory is near and three quarters is far."
                ),
                standard=(
                    "The operating system sees one address space and "
                    "four NUMA nodes. Lit is node 1: processor 1 and the "
                    "4 TB on its own memory controller. A core there "
                    "reaches that 4 TB over its own channels and the "
                    "other 12 TB through another processor, across a UPI "
                    "link. The links are drawn as one block marked "
                    "topology to confirm, because Dell's wiring of them "
                    "was not on the pages read. A quarter local, three "
                    "quarters remote: that ratio is the machine."
                ),
                expert=(
                    "One address space, four NUMA nodes of 4 TB. Node 1 "
                    "lit: 4 TB local, 12 TB behind UPI. Link topology "
                    "to confirm."
                ),
            ),
            camera=boards,
            region_ids=_NODE_ONE,
            layer_reveal=_SILICON,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="twelve-terabytes-striped",
            title="Twelve terabytes, dealt out evenly",
            script=L(
                novice=(
                    "A database loads 12 terabytes of data into memory. "
                    "It has been told to spread the data evenly, one "
                    "page at a time, across all four processors' memory, "
                    "like dealing cards to four players. Every bank on "
                    "the map now holds part of it: 3 terabytes beside "
                    "each processor, with 1 terabyte spare. It is a tidy "
                    "result and nothing is overfull. Soon all 240 cores "
                    "will start reading that data."
                ),
                standard=(
                    "A 12 TB in-memory database loads with its memory "
                    "policy set to interleave: pages are allocated "
                    "round-robin over the four nodes, 3 TB on each, 1 TB "
                    "free on each. Interleaving is a common default for "
                    "one large process because no node fills first. "
                    "Placement is decided now, at allocation, and pages "
                    "stay where they are put. Next, one thread per core "
                    "starts querying."
                ),
                expert=(
                    "12 TB loaded, policy interleave: 3 TB per node. "
                    "Placement fixed at allocation. Queries next."
                ),
            ),
            camera=boards,
            region_ids=[*_BANKS],
            layer_reveal=_SILICON,
            trace_cursor=4,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The data is spread evenly over four processors' "
                        "memory. When a core goes to read a piece of "
                        "data, how often will it find that piece in its "
                        "own processor's memory?"
                    ),
                    standard=(
                        "Pages are striped evenly over four nodes. What "
                        "share of a thread's accesses land on its own "
                        "node?"
                    ),
                    expert="Interleaved over four nodes: p_local?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Every time, because the server has one "
                            "memory and every core can use all of it."
                        ),
                        standard="All of them: it is one address space.",
                        expert="1: one address space.",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "About half the time, because near and far "
                            "are the only two possibilities."
                        ),
                        standard="About half: a page is either local or remote.",
                        expert="1/2: local or remote.",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "One time in four. Only one access in four "
                            "finds its data close by, because only a "
                            "quarter of the data is there."
                        ),
                        standard="A quarter: one access in four is local.",
                        expert="1/4: one access in four.",
                    )),
                ],
                explanation=L(
                    novice=(
                        "One memory does not mean one place. The data "
                        "was dealt out evenly, so a quarter of it sits "
                        "beside each processor, and a core has no way "
                        "to know its piece will be in its own quarter. "
                        "So one access in four is local and the other "
                        "three have to reach across to another "
                        "processor."
                    ),
                    standard=(
                        "With pages striped over n nodes a thread's page "
                        "is on its own node with probability 1/n. For "
                        "four sockets one access in four is local and "
                        "three in four cross a socket link."
                    ),
                    expert="p_local = 1/n = 1/4: one access in four is local.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Most of the memory is remote",
            script=L(
                novice=(
                    "Queries are running, and the links in the middle of "
                    "the map are lit because they are busy. Each core "
                    "finds its data close by only one time in four. The "
                    "other three times it reaches across to another "
                    "processor, and that takes longer. In this twin a "
                    "far read costs 1.7 near ones, an example figure, so "
                    "the average read costs about one and a half: 1.525. "
                    "The links also fill up before the memory does. "
                    "Nothing is broken here. This is what one big pool "
                    "of memory costs when nobody decides where things go."
                ),
                standard=(
                    "The query phase, interleaved. Of every 10,000 "
                    "accesses 2,500 are local and 7,500 cross a socket "
                    "link. With a remote access at 1.7 times a local one "
                    "(illustrative), the average is 0.25 + 0.75 x 1.7 = "
                    "1.525. The links, at an illustrative 40 GB/s per "
                    "socket pair each way, hold each socket's threads to "
                    "160 GB/s where its channels could carry 281.6. "
                    "Four sockets give one memory image, and most of it "
                    "is remote to whichever core asks."
                ),
                expert=(
                    "Interleaved: p_local 0.25, latency 1.525 x local, "
                    "160 GB/s per socket, interconnect-bound. Ratio 1.7 "
                    "and 40 GB/s link capacity illustrative."
                ),
            ),
            camera=boards,
            region_ids=[*_CPUS, *_BANKS, _LINKS],
            layer_reveal=_SILICON,
            trace_cursor=5,
            duration_ms=32_000,
        ),
        TourStep(
            id="each-thread-beside-its-data",
            title="The same work, placed",
            script=L(
                novice=(
                    "The database has been restarted with one change. It "
                    "split its data into four parts, one beside each "
                    "processor, and each group of cores works on the "
                    "part next to it. The same queries run on the same "
                    "hardware. Now nine reads in ten are close by, and "
                    "the average read costs 1.07 near ones where it cost "
                    "1.525, using the same example figure for a far "
                    "read. Each processor can also use everything its "
                    "own memory can supply. Nothing was bought. The data "
                    "was put somewhere sensible."
                ),
                standard=(
                    "The same query phase after a NUMA-aware reload: "
                    "four partitions, one per node, threads bound to "
                    "their own. Only the shared 10% of accesses leaves "
                    "the node, so 9,000 in 10,000 are local and the "
                    "average is 0.9 + 0.1 x 1.7 = 1.07 times local "
                    "(illustrative ratio). The channels, not the links, "
                    "now set the bandwidth: 281.6 GB/s per socket. "
                    "Sockets, memory and data are identical to the "
                    "interleaved run; a test holds the two steps to "
                    "differing only in placement."
                ),
                expert=(
                    "NUMA-aware: p_local 0.9, 1.07 x local, 281.6 GB/s "
                    "per socket, channel-bound (illustrative ratio). "
                    "Otherwise identical to the interleaved step."
                ),
            ),
            camera=boards,
            region_ids=[*_CPUS, *_BANKS],
            layer_reveal=_SILICON,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="a-quarter-goes-with-the-socket",
            title="A quarter of the memory goes with the socket",
            script=L(
                novice=(
                    "Processor 4 is taken out of use, and its corner of "
                    "the map goes dark. Its 16 memory modules are still "
                    "in their slots and nothing is wrong with them. But "
                    "each module is wired to the one processor beside "
                    "it, so with processor 4 out, no other processor "
                    "can reach them. The memory counter falls from 16 "
                    "terabytes to 12, exactly a quarter less. The twin "
                    "is showing a sum here. It does not claim Dell "
                    "supports running the server on three processors."
                ),
                standard=(
                    "Socket 4 goes offline and its quadrant goes dark. "
                    "Its 16 DIMMs are untouched and unreachable: a DIMM "
                    "hangs off one processor's memory controller and no "
                    "other. Memory online falls from 16 TB to 12 TB, "
                    "exactly a quarter, and three of the database's four "
                    "partitions stay loaded. Whether Dell supports a "
                    "three-processor configuration was not on the pages "
                    "read; the beat shows who owns the memory, not a "
                    "service procedure."
                ),
                expert=(
                    "Socket 4 offline: 16 DIMMs unreachable, 12 TB "
                    "online, 9 of 12 TB loaded. Three-socket support "
                    "not confirmed."
                ),
            ),
            camera=boards,
            region_ids=_THREE_NODES,
            layer_reveal=_SILICON,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="what-four-sockets-buy",
            title="What four sockets buy, and what they cost",
            script=L(
                novice=(
                    "The server is whole again: four processors, 16 "
                    "terabytes, and the database in memory with each "
                    "part beside the cores that use it. Four processors "
                    "buy one pool of memory bigger than a smaller server "
                    "can hold. The cost is that the pool is in four "
                    "places, and software has to be told to keep each "
                    "worker next to its own data. Left alone, most of "
                    "the memory is far from whichever core asks for it. "
                    "The cost of a far read and the speed of the links "
                    "in this tour were example figures."
                ),
                standard=(
                    "Restored: four sockets, 16 TB online, 12 TB placed "
                    "NUMA-aware. The R960 sells an address space of up "
                    "to 16 TB. Its price is four NUMA nodes, and on "
                    "identical hardware placement moves the average "
                    "access from 1.525 to 1.07 times local and the "
                    "bandwidth from 160 to 281.6 GB/s per socket in "
                    "this illustrative model. The R9810 twin is the "
                    "other end: one socket, nothing to cross."
                ),
                expert=(
                    "Restored. 16 TB in four nodes. Placement: 1.525 x "
                    "to 1.07 x, 160 to 281.6 GB/s per socket "
                    "(illustrative). Compare R9810: 1S."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="r960-tour",
        title="Four sockets, one memory",
        intro=L(
            novice=(
                "A guided walk through a four-processor server loading a "
                "very large database twice and counting how far away its "
                "memory is each time, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through the R960's placement trace. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated R960 NUMA placement. Pause to explore; resume restores framing.",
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
