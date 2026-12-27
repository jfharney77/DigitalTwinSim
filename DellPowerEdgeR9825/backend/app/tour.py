"""The narrated tour of the PowerEdge R9825 consolidation: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the old row and the new server, open the server
down to its processors and memory, pin the consolidation trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``thirteen-off-none-stranded``: the old row is powered
off, the retired counter goes from 0 to 13, and the stranded counter stays at
zero. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat is
the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what a rack shows from outside: the old row, the network, the
       server's footprint, and the parts of the server reached from its
       front and rear faces
    1  under the lid: the fans
    2  the processors and memory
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
SIGNATURE_STEP_ID = "thirteen-off-none-stranded"

_OUTSIDE = 0
_LID_OFF = 1
_SILICON = 2

_OLD = [f"old-s{i:02d}" for i in range(1, 14)]
_CPUS = ["cpu-1", "cpu-2"]
_DIMMS = ["dimm-1a", "dimm-1b", "dimm-2a", "dimm-2b"]
_FANS = [f"fan-{i}" for i in range(1, 6)]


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
    """The R9825 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-row-and-a-box",
            title="A row of servers, and the one that replaces it",
            script=L(
                novice=(
                    "On the left are thirteen servers from a few years "
                    "ago, stacked in a rack. On the right is one new "
                    "server, the Dell PowerEdge R9825, drawn large so we "
                    "can look inside it later. Dell says a server of "
                    "this new generation can replace thirteen older "
                    "ones. This tour takes that claim and works through "
                    "it. Right now the thirteen are running 104 programs "
                    "between them, and the new server has not arrived."
                ),
                standard=(
                    "On the left, thirteen two-socket 2U servers: 416 "
                    "cores and 104 workloads in 26 rack units. On the "
                    "right, the Dell PowerEdge R9825, a 3U server with "
                    "two AMD EPYC processors and up to 512 cores, "
                    "announced in May 2026. Dell claims 13-to-1 "
                    "consolidation for this server generation. The old "
                    "row's build is this twin's example, since Dell has "
                    "not published its own."
                ),
                expert=(
                    "13 x 2U legacy, 416 cores, 104 workloads, 26U. "
                    "R9825: 3U 2S EPYC Venice, 512 cores. Dell claims "
                    "13:1; baseline unpublished."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="three-units-beside-twenty-six",
            title="Three rack units beside twenty-six",
            script=L(
                novice=(
                    "The new server is bolted into the rack. The small "
                    "box at the bottom shows its real size next to the "
                    "old stack: 3 slots high against 26. The big drawing "
                    "above it is the same server, enlarged. Notice that "
                    "the rack is now fuller than it was, not emptier. "
                    "The old servers cannot leave until their work has "
                    "somewhere to go, so a replacement starts by taking "
                    "up more room."
                ),
                standard=(
                    "The R9825 is racked. The footprint box is drawn at "
                    "the old row's scale: 3U beside 26U, by Dell's "
                    "dimensions for the server. Occupied space rises "
                    "from 26U to 29U, because the old row stays until it "
                    "is empty. A site with no three spare rack units "
                    "cannot begin."
                ),
                expert="R9825 racked: 3U beside 26U. Occupied 26U -> 29U. No AC.",
            ),
            camera=frame(*_OLD, "new-3u"),
            region_ids=[*_OLD, "new-3u"],
            layer_reveal=_OUTSIDE,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="cores-come-online",
            title="512 cores come online",
            script=L(
                novice=(
                    "We lift the lid and look at the middle of the "
                    "server. These two large squares are its "
                    "processors, and the strips beside them are memory. "
                    "A processor is divided into cores, and each core "
                    "can run one piece of work at a time. An old server "
                    "in the row has 32 cores. Each of these two "
                    "processors has 256. When the server is switched "
                    "on, the counter goes from 0 to 512 cores. One "
                    "processor here matches eight of the old servers."
                ),
                standard=(
                    "With the lid off: two EPYC processors, each between "
                    "two banks of eight DDR5 slots. Dell lists up to 256 "
                    "cores per processor, so when the host powers on, "
                    "cores online goes from 0 to 512. One socket holds "
                    "as many cores as eight of the old row's servers. "
                    "The server idles at about 600 W, an illustrative "
                    "figure, since Dell lists no processor power ratings."
                ),
                expert=(
                    "2 x 256 cores, 32 DDR5 slots. coresOnline 0 -> 512. "
                    "Idle ~600 W (illustrative)."
                ),
            ),
            camera=frame(*_CPUS, *_DIMMS, *_FANS),
            region_ids=[*_CPUS, *_DIMMS],
            layer_reveal=_SILICON,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-sum-before-the-move",
            title="The sum, before anything moves",
            script=L(
                novice=(
                    "The new server is now on the same network as the "
                    "old ones, shown by the stripe in the middle. Before "
                    "any program moves, somebody does the sum. Thirteen "
                    "old servers with 32 cores each is 416 cores. The "
                    "new server has 512. So it all fits, with 96 to "
                    "spare, even if a new core were no faster than an "
                    "old one. This is also when the most power is in "
                    "use: every old server working and the new one "
                    "idling, about 5,800 watts as an illustrative figure."
                ),
                standard=(
                    "The server joins the cluster and the capacity check "
                    "is done first. Counting a new core as exactly one "
                    "old core, the row needs 416 and the server has 512. "
                    "Sixteen servers of this build would fit by that "
                    "count, but only nine of the old generation's "
                    "densest build, so Dell's 13 depends on which row it "
                    "meant. Total draw peaks here at about 5.8 kW, an "
                    "illustrative figure: more power before less."
                ),
                expert=(
                    "Joined. 416 <= 512 at 1:1; fits 16 at 32 cores, 9 "
                    "at 56. Peak ~5.8 kW (illustrative)."
                ),
            ),
            camera=frame(*_OLD, "dc-network", *_CPUS, *_DIMMS),
            region_ids=[*_OLD, "dc-network", *_CPUS],
            layer_reveal=_SILICON,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="one-restart-each",
            title="The move: one planned restart each",
            script=L(
                novice=(
                    "Now the programs move across the network, and this "
                    "is the slow part. Each one is shut down on its old "
                    "server and started again on the new one, at a time "
                    "its owner has agreed to. They cannot be moved "
                    "while running, because the old servers use Intel "
                    "processors and the new one uses AMD. One old "
                    "server went first as a trial. The other twelve "
                    "follow over about two weeks, an illustrative "
                    "figure. At the end the count is 0 on the old side, "
                    "104 on the new, and none lost. Each small square on "
                    "the map is one program. The old servers are empty "
                    "but still switched on, dashed with an orange dot: "
                    "the way back. The trace page works out how long to "
                    "keep them."
                ),
                standard=(
                    "The longest stage. After a pilot of one server, "
                    "the other twelve are drained in waves over about "
                    "two weeks, an illustrative figure. The old row is "
                    "Intel and the R9825 is AMD, and hypervisors do not "
                    "live-migrate across processor vendors, so each "
                    "workload takes one planned restart. The ledger "
                    "ends at 0 on the old row, 104 on the new server, 0 "
                    "stranded, with 416 of 512 cores committed. Each pip "
                    "is a workload, and a dashed server with an ember is "
                    "drained and still on: the way back. The trace page "
                    "works out how long to keep it."
                ),
                expert=(
                    "Cold migration in waves, ~2 weeks (illustrative). "
                    "Ledger 0 / 104 / 0; 104 restarts; 416 of 512 "
                    "cores. Old row drained, powered (embers). Hold "
                    "length: see the trace page."
                ),
            ),
            camera=frame(*_OLD, "dc-network", *_CPUS, *_DIMMS),
            region_ids=[*_OLD, "dc-network", *_CPUS, *_DIMMS],
            layer_reveal=_SILICON,
            trace_cursor=6,
            duration_ms=32_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Every one of the thirteen old servers is now empty, and "
                        "every one is still switched on. The trace keeps a count of "
                        "old servers that are retired. What do you think that count "
                        "reads at this moment?"
                    ),
                    standard=(
                        "All thirteen old servers are drained and all are still "
                        "powered. What does the retired count read right now?"
                    ),
                    expert=(
                        "Thirteen drained, all powered. Retired count now?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Thirteen, because every old server has already handed "
                            "over all of its work"
                        ),
                        standard=(
                            "Thirteen: every old server is already empty"
                        ),
                        expert=(
                            "13, all empty"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Zero. A server only counts as retired when it is both "
                            "drained and off, and none is off yet"
                        ),
                        standard=(
                            "Zero: retired means both drained and off, and none is "
                            "off yet"
                        ),
                        expert=(
                            "0; retired = drained and off"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One, the server that was emptied first as the trial "
                            "run before the others"
                        ),
                        standard=(
                            "One: the pilot server, emptied before the waves"
                        ),
                        expert=(
                            "1, the pilot"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The count only includes servers that are both drained and "
                        "off. Emptying a server is not enough. So it stays at 0 "
                        "until the old row is switched off, and then goes straight "
                        "to 13. A second count, of workloads left on a switched-off "
                        "server, reads 0 the whole way through. Switching off is "
                        "also the first moment the project uses less electricity "
                        "than doing nothing would."
                    ),
                    standard=(
                        "Retired counts servers that are both drained and off, so "
                        "it goes from 0 to 13 when the row is powered off and not a "
                        "step earlier. Stranded, workloads on a powered-off server, "
                        "reads 0 throughout. It is also the first step on which the "
                        "project uses less power than doing nothing."
                    ),
                    expert=(
                        "Retired = drained and off: 0 to 13 at power-off, not "
                        "before. Stranded 0 throughout."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Thirteen off, none stranded",
            script=L(
                novice=(
                    "After a week of running side by side, the old "
                    "servers are switched off. Look at the left: all "
                    "thirteen are dark. Two counters tell the story. "
                    "Old servers retired has gone from 0 to 13. "
                    "Programs stranded, meaning programs left on a "
                    "server that is switched off, still reads 0. The "
                    "twin works that number out server by server, so "
                    "it would show if even one had been switched off "
                    "too soon. A server counts as retired only when it "
                    "is both empty and off. Power drops to about 1,850 "
                    "watts, an illustrative figure, from 5,200 at the "
                    "start."
                ),
                standard=(
                    "The old row is powered off. Retired counts servers "
                    "that are both drained and off, and it goes from 0 "
                    "to 13 here and not a step earlier. Stranded counts "
                    "workloads on a powered-off server, computed from "
                    "the same per-server plan, and it reads 0 as it has "
                    "on every step. Draw falls to the new server's "
                    "alone, about 1.85 kW against 5.2 kW at the start, "
                    "both illustrative. This is the first step on which "
                    "the project uses less power than doing nothing."
                ),
                expert=(
                    "Old row off. retired 0 -> 13 (drained and off); "
                    "stranded 0, computed per host. ~1.85 kW vs 5.2 kW "
                    "(illustrative)."
                ),
            ),
            camera=frame(*_OLD, "new-3u", *_CPUS),
            region_ids=["new-3u", *_CPUS],
            layer_reveal=_SILICON,
            trace_cursor=8,
            duration_ms=32_000,
        ),
        TourStep(
            id="what-three-units-hold",
            title="What three rack units now hold",
            script=L(
                novice=(
                    "The old servers have been taken out, and the lid "
                    "is back on. One server in 3 slots now runs the 104 "
                    "programs that used to need thirteen servers in 26 "
                    "slots, on about a third of the power as an "
                    "illustrative figure. One thing got worse. A broken "
                    "server used to stop 8 programs, and now it would "
                    "stop all 104. So in practice people buy two of "
                    "these, one to stand by. Thirteen for two is the "
                    "honest ratio, and still a large saving."
                ),
                standard=(
                    "The end state: 104 workloads on one server in 3U, "
                    "416 of 512 cores committed, 23U returned to the "
                    "room, about 1.85 kW where the row drew 5.2 kW, "
                    "both illustrative. The sum leaves out the failure "
                    "domain: one host down used to stop 8 workloads and "
                    "now stops 104. A real design adds a second server, "
                    "and the ratio that survives is 13 to 2. Per-core "
                    "software licences do not shrink with the rack."
                ),
                expert=(
                    "104 workloads, 3U, 416 of 512 cores, 23U freed, "
                    "~1.85 kW (illustrative). Failure domain 8 -> 104; "
                    "N+1 makes it 13:2."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="r9825-tour",
        title="One server in place of a row",
        intro=L(
            novice=(
                "A guided walk through the replacement of thirteen old "
                "servers by one new one, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the tour "
                "waits for you."
            ),
            standard=(
                "A narrated walk through one R9825 taking over a row's work. "
                "Watch it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated R9825 consolidation. Pause to explore; resume restores framing.",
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
