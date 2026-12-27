"""The narrated tour of the PowerEdge XE8812 rack — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the rack drawn as a cooling circuit, peel it from
the plant and manifolds you can see from outside, to the cold-plate branches
under each board, to the silicon under the plates, pin the bring-up trace at
the moments that carry the story, and narrate each one. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``every-watt-in-liquid``: at full load the heat into
the coolant equals the electrical load exactly, and the heat into air is
zero because there is no fan to move any. Every claim the scripts make is
one the engine, the anatomy or ``tests/test_engine.py`` already makes; the
trace index named in each beat is the step whose description says the same
thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``RackAnatomy`` is unchanged:

    0  what you see from outside: power shelves, rack management,
       manifolds, the coolant plant and facility water
    1  the cold-plate branches and their leak and flow sensors
    2  the silicon under the plates: GPUs, CPUs, NVLink, SuperNICs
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

from .anatomy import BOARDS
from .leveling import L
from .models import RackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "every-watt-in-liquid"

_OUTSIDE = 0
_PLATES = 1
_SILICON = 2

_GPUS = [f"gpu{g}-{b}" for b in BOARDS for g in range(1, 5)]
_CPUS = [f"cpu-{b}" for b in BOARDS]
_NVLINK = [f"nvlink-{b}" for b in BOARDS]
_NICS = [f"nic-{b}" for b in BOARDS]
_BRANCHES = [f"branch-{b}" for b in BOARDS]
_SENSORS = [f"sensor-{b}" for b in BOARDS]
_PLANT = ["supply-manifold", "return-manifold", "cdu", "facility-water"]


def layer_map(anatomy: RackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"gpu", "cpu", "nvlink", "network"}:
            layers[region.id] = _SILICON
        elif region.kind in {"coldplate", "sensor"}:
            layers[region.id] = _PLATES
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: RackAnatomy) -> Tour:
    """The XE8812 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-rack-with-no-fans",
            title="A rack with no fans",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XE8812 rack, a machine for "
                    "scientific computing: climate models, chemistry, "
                    "genetics. We are looking at the front of it, drawn as "
                    "its plumbing, because the plumbing is what makes it "
                    "unusual. There are no fans anywhere in this picture; you will not "
                    "find one. Every hot chip in here is cooled by liquid and "
                    "nothing else. Dell announced this machine in June 2026 "
                    "and says it will be available in early 2027, so this "
                    "is a model of the design, not a real rack running. "
                    "Right now it is dry and dark."
                ),
                standard=(
                    "This is the Dell PowerEdge XE8812, an HPC and AI rack "
                    "built on NVIDIA Vera Rubin NVL4, up to 144 GPUs per "
                    "rack. It is drawn as a cooling circuit because that is "
                    "its point: Dell describes it as fanless and 100% direct "
                    "liquid-cooled, and there is no fan and no air path "
                    "anywhere in the drawing. Announced June 22, 2026, with "
                    "availability in early 2027 according to Dell, so this "
                    "models the design. The rack is plumbed, dry, and dark."
                ),
                expert=(
                    "XE8812: Vera Rubin NVL4, 144 GPUs/rack, fanless 100% "
                    "DLC. Drawn as the loop. Announced 2026-06-22, GA early "
                    "2027. Dry and dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="liquid-before-the-first-watt",
            title="Liquid before the first watt",
            script=L(
                novice=(
                    "The first thing that happens is not electricity, it is "
                    "water. The coolant plant at the bottom fills the pipes. "
                    "Liquid climbs the pipe on the left, runs along a channel "
                    "under each board, and comes back down the pipe on the "
                    "right. Air bubbles are bled out and the pumps start. "
                    "Only when liquid is moving can anything be allowed to "
                    "get hot, because in this rack there is no other way to "
                    "carry heat away."
                ),
                standard=(
                    "Bring-up starts with liquid, not power. The coolant "
                    "distribution unit, or CDU, fills the loop: up the supply "
                    "manifold on the left, through the cold-plate branch "
                    "under every board, back down the return manifold on the "
                    "right. The loop is degassed and the pumps start. Flow is "
                    "above zero while the electrical load is still zero, and "
                    "that order is pinned by the tests: with no fans, liquid "
                    "strictly precedes the first watt."
                ),
                expert=(
                    "CDU fills, degasses, primes. Flow > 0 at IT = 0: "
                    "flow-before-first-watt, asserted."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_PLANT, *_BRANCHES],
            layer_reveal=_PLATES,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="every-branch-checked",
            title="Every branch checked before power",
            script=L(
                novice=(
                    "Now the slowest step of the whole start-up. The pumps "
                    "come up to full speed, and sensors on each board's "
                    "channel check for leaks and make sure enough liquid is "
                    "flowing. A board is only allowed to switch on after its "
                    "own channel passes. That caution is the price of having "
                    "no fans: a board without flowing liquid under it has "
                    "nothing else to cool it, and its chips would overheat in "
                    "seconds."
                ),
                standard=(
                    "The longest stage of the trace. The pumps reach design "
                    "flow, and each branch is verified on its own: a pressure "
                    "hold proves no leaks, especially at the quick "
                    "disconnects where trays couple to the manifolds, and "
                    "each flow sensor must read what its cold plates need. "
                    "Power is released one branch at a time. This is the "
                    "honest cost of a fanless rack: a branch without flow "
                    "leaves its board with no heat path at all."
                ),
                expert=(
                    "Max dwell: per-branch leak and flow verify at design "
                    "flow; power gated per branch. Modeled, not published."
                ),
            ),
            camera=frame(*_BRANCHES, *_SENSORS),
            region_ids=[*_BRANCHES, *_SENSORS],
            layer_reveal=_PLATES,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="vera-boots",
            title="Two Vera CPUs on every board",
            script=L(
                novice=(
                    "Under the cooling plates are the chips. Power reaches "
                    "the boards, and first the main processors start: two "
                    "NVIDIA Vera processors on each board, each with 88 "
                    "calculating cores. The graphics chips beside them are "
                    "still asleep. Every board starts at the same moment, and "
                    "the heat from all these processors goes into the liquid "
                    "channel right underneath them."
                ),
                standard=(
                    "Under the plates, the silicon. With every branch "
                    "verified, the busbar feeds the boards and the two Vera "
                    "CPUs on each board boot. NVIDIA specifies Vera at 88 "
                    "cores, so two per board is the 176 cores Dell quotes, up "
                    "from 144 on the Grace-based generation. All 36 boards "
                    "boot in lockstep, and their heat lands in the branch "
                    "beneath them."
                ),
                expert=(
                    "2x Vera per board (88 cores each, 176/board) boot in "
                    "lockstep; heat to the branch."
                ),
            ),
            camera=frame(*_CPUS),
            region_ids=_CPUS,
            layer_reveal=_SILICON,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="four-and-no-more",
            title="Four GPUs to a domain, and no more",
            script=L(
                novice=(
                    "The graphics chips have woken, four on each board, and "
                    "now each board's four are joined by NVIDIA's fast "
                    "private wiring, called NVLink, into one small group "
                    "that can share memory. The count jumps from zero to "
                    "four in one step, and stops there. Another Dell rack in "
                    "this collection joins 72 chips into one enormous group "
                    "for training giant AI models. This one keeps its groups "
                    "small on purpose, because scientific programs are "
                    "usually written to split their work across many "
                    "computers and talk over a network."
                ),
                standard=(
                    "The Rubin GPUs are awake, four per board, and each "
                    "board's NVLink fuses its four into one NVL4 domain. The "
                    "counter snaps from zero to four atomically, and four is "
                    "its ceiling: the rack now holds 36 small domains, not "
                    "one large one. That is the contrast with the XE9712 "
                    "twin's 72-GPU domain. HPC codes decompose across many "
                    "nodes and exchange data over MPI, so a small domain and "
                    "a fast fabric fit them better than one giant domain."
                ),
                expert=(
                    "NVL4 fuse: gpusInDomain 0 to 4, atomic, ceiling 4; "
                    "36 domains. Contrast NVL72; HPC scales over MPI."
                ),
            ),
            camera=frame(*_GPUS, *_NVLINK),
            region_ids=[*_GPUS, *_NVLINK],
            layer_reveal=_SILICON,
            trace_cursor=6,
            duration_ms=32_000,
        ),
        TourStep(
            id="fabric-joins-the-domains",
            title="The fabric joins the domains",
            script=L(
                novice=(
                    "To work together beyond four chips, each board uses its "
                    "network cards, called SuperNICs, shown to the right of "
                    "the chips. They connect every board to every other "
                    "board, and to other racks. At the Doudna supercomputer "
                    "being built for the US Department of Energy, that "
                    "network is NVIDIA's Quantum-X800 InfiniBand. The network "
                    "cards make heat too, and they sit on the same liquid "
                    "channel as everything else."
                ),
                standard=(
                    "Past the domain, the ConnectX-9 SuperNICs train onto "
                    "the scale-out fabric, and the 36 small domains become "
                    "one machine the way HPC clusters always have: over the "
                    "network, with RDMA. At NERSC's Doudna, Dell's release "
                    "names NVIDIA Quantum-X800 InfiniBand. The NICs sit on "
                    "their board's cold-plate branch as well, so their heat "
                    "goes to liquid too."
                ),
                expert=(
                    "ConnectX-9 onto the fabric (Quantum-X800 at Doudna). "
                    "Domains join over RDMA/MPI. NICs cold-plated."
                ),
            ),
            camera=frame(*_NICS, *_NVLINK),
            region_ids=[*_NICS, *_NVLINK],
            layer_reveal=_SILICON,
            trace_cursor=7,
            duration_ms=26_000,
            # Spec 29: asked after this beat is narrated; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The rack is about to run at full load, about 300 kilowatts in "
                        "this illustrative trace. Every watt of that becomes heat. The "
                        "pumps have been pushing coolant round at a steady rate since "
                        "before anything was switched on. What do you think happens at "
                        "full load?"
                    ),
                    standard=(
                        "The rack is about to reach full load, about 300 kW in this "
                        "illustrative trace. The pumps have run at design flow since "
                        "before the first watt. What does the loop do with the heat?"
                    ),
                    expert=(
                        "Full load, about 300 kW (illustrative), pumps at design flow "
                        "since before power: outcome?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The pumps push the coolant round faster and faster as the load "
                            "climbs, so the coolant stays at the same temperature"
                        ),
                        standard=(
                            "The pumps speed up with the load, so the coolant's temperature "
                            "rise stays near zero"
                        ),
                        expert=(
                            "Flow scales with load; rise held near zero"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The pumps carry on at the same rate. The coolant simply comes "
                            "back about 10 degrees warmer, and none of the heat goes into "
                            "the room's air"
                        ),
                        standard=(
                            "The flow stays the same and the coolant returns about 10 "
                            "degrees warmer, with no heat to air"
                        ),
                        expert=(
                            "Same flow, about 10 degrees rise, zero to air"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Most of the heat goes into the coolant, but a small share "
                            "leaks into the room's air from the parts that have no cold "
                            "plate on them"
                        ),
                        standard=(
                            "Most of it goes to liquid, and a few percent reaches room air "
                            "from parts without cold plates"
                        ),
                        expert=(
                            "Mostly liquid; a few percent to air"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "At full load the heat going into the coolant equals the "
                        "electrical load exactly, and the heat going into air is zero, "
                        "because nothing in the trays can move air. The pumps are still "
                        "running at the same rate as before the first watt. The coolant "
                        "just warms up more on its way through: it now rises about 10 "
                        "degrees across the rack. All of that heat leaves through one "
                        "return pipe to the building's water."
                    ),
                    standard=(
                        "At full load the heat into the coolant equals the electrical "
                        "load exactly, with no tolerance, and the heat into air is "
                        "zero, because nothing in the trays can move air. The pump flow "
                        "is the same as before the first watt, so the coolant now rises "
                        "about 10 degrees across the rack, and all of it leaves through "
                        "one return manifold to facility water."
                    ),
                    expert=(
                        "Liquid heat equals IT load exactly; air term zero. Flow "
                        "unchanged since before the first watt, so about 10 degrees "
                        "rise, all out through one return manifold."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Every watt leaves in liquid",
            script=L(
                novice=(
                    "This is the most important moment in the tour. A big "
                    "job starts and the rack goes to full power, about 300 "
                    "kilowatts in this model, as much as a couple of hundred "
                    "homes. Watch the heat counters. The heat carried away "
                    "by the liquid is exactly equal to the power going in, "
                    "down to the last watt. The heat carried away by air is "
                    "zero. Not small: zero, because nothing in this rack can "
                    "move air. All of it flows along the lit channels, down "
                    "the return pipe on the right, and out to the building's "
                    "water through the coolant plant at the bottom."
                ),
                standard=(
                    "This is the idea the rack is built around. At full "
                    "load, about 300 kW in this illustrative trace, the heat "
                    "into the coolant equals the electrical load exactly, "
                    "with no tolerance, and the heat into air is zero, "
                    "because nothing in the trays can move air. It is the "
                    "IR7000 twin's heat balance with the air term deleted. "
                    "At the same pump flow as before the first watt, the "
                    "coolant now rises about 10 degrees across the rack, and "
                    "all of it leaves through one return manifold to "
                    "facility water."
                ),
                expert=(
                    "Full load ~300 kW: liquidWatts == itWatts exactly, "
                    "airWatts == 0. IR7000 balance, air term deleted. "
                    "ΔT ~10 °C at fixed flow; one heat exit."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_BRANCHES, *_PLANT],
            layer_reveal=_SILICON,
            trace_cursor=8,
            duration_ms=40_000,
        ),
        TourStep(
            id="still-no-air",
            title="Still no fans, still no air",
            script=L(
                novice=(
                    "An hour later the rack is still running flat out, and "
                    "the story has not changed: power in equals heat into "
                    "the liquid, heat into the air is zero, and there are "
                    "still no fans. Each board's group is still four chips, "
                    "and the network still joins them up. Two ideas, both "
                    "about leaving something out: no fans at all, and no "
                    "giant group of chips. Dell says this machine will be "
                    "available in early 2027."
                ),
                standard=(
                    "Steady at full load, the ledger still closes: liquid "
                    "heat equals electrical load, air heat is zero, fans "
                    "installed is zero. Each board's domain is still four "
                    "GPUs, joined by the fabric. The platform's two bets are "
                    "both about what it leaves out: no fans, and no giant "
                    "NVLink domain. Announced June 2026; Dell says "
                    "available early 2027."
                ),
                expert=(
                    "Steady: liquid = IT, air 0, no fans; domain 4 x 36. "
                    "GA early 2027 (Dell)."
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
        id="xe8812-tour",
        title="Inside an XE8812 rack, as it comes up",
        intro=L(
            novice=(
                "A guided walk through a rack with no fans as it starts up, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the fanless NVL4 rack while it comes "
                "up. Watch it play, or pause and explore; Resume tour brings "
                "the camera back."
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
