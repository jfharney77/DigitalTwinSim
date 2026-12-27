"""The narrated tour of the Multi-Instance GPU twin: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera across the GPU map, peel it from the shared parts down to
the memory and then the compute of each instance, pin the trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``sliced-in-hardware``: instance 2's application
faults and the other three instances keep their work and their lit regions.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what every instance shares: host link, power, heat sink, and the
       driver's configuration
    1  an instance's memory side: memory slices and engines
    2  an instance's compute side: SM slices and L2 cache banks
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import GpuAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "sliced-in-hardware"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="h100-card",
        url="/photos/h100-card-1600.webp",
        caption=(
            "An NVIDIA H100 PCIe card, the GPU this twin slices. MIG divides what"
            " is on the die under the shroud. The heatsink that fills the card "
            "and the PCIe edge connector at the bottom are one each, and every "
            "instance shares them."
        ),
        credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "h100-card": ["heatsink", "host-link"],
}

_SHARED = 0
_MEMORY = 1
_COMPUTE = 2

_STRIPS = ["host-link", "power", "heatsink"]
_PARTS = ("sm", "l2", "mem", "engine")
_MEMS = [f"mem-i{i}" for i in range(1, 5)]
_SMS = [f"sm-i{i}" for i in range(1, 5)]
#: The instances that must not notice, and everything each of them owns.
_SURVIVORS = [f"{part}-i{i}" for i in (1, 3, 4) for part in _PARTS]


def layer_map(anatomy: GpuAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"compute", "cache"}:
            layers[region.id] = _COMPUTE
        elif region.kind in {"memory", "engine"}:
            layers[region.id] = _MEMORY
        else:
            layers[region.id] = _SHARED
    return layers


def build_tour(anatomy: GpuAnatomy) -> Tour:
    """The MIG tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-gpu-many-users",
            title="One GPU, more than one user",
            script=L(
                novice=(
                    "This is a map of one NVIDIA H100, a graphics chip used "
                    "in data centres for artificial intelligence. It is "
                    "large and expensive, and one job seldom needs all of "
                    "it, so it gets shared. There are two ways to share. "
                    "Jobs can take turns on the whole chip, or the chip can "
                    "be cut into smaller chips and each job given one. The "
                    "second way is called Multi-Instance GPU, or MIG. The "
                    "four faint rows are the four smaller GPUs this one is "
                    "about to become. Nothing has been cut yet."
                ),
                standard=(
                    "One NVIDIA H100 with 80 GB of memory, idle, MIG mode "
                    "off: a single device. A GPU can be shared by letting "
                    "processes take turns on all of it, which is "
                    "time-slicing, or by partitioning it in hardware, "
                    "which is Multi-Instance GPU. The dim lanes are the "
                    "four GPU instances that do not exist yet. Two counters "
                    "will carry the comparison, both computed from the "
                    "same demand: neighbours disturbed, and idle capacity "
                    "stranded."
                ),
                expert=(
                    "H100 80 GB, MIG off, one device. Lanes are the GIs to "
                    "come. Counters compare MIG with time-slicing."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SHARED,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="what-stays-shared",
            title="What every instance will still share",
            script=L(
                novice=(
                    "The chip is switched into MIG mode, which can only be "
                    "done while nothing is running on it. Three tall strips "
                    "light up on the left. They are the cable that joins "
                    "the chip to the computer, the electricity that feeds "
                    "it, and the cooler that takes its heat away. However "
                    "the chip is cut, these three are shared by everyone, "
                    "which is why they are drawn across every row. The "
                    "small block at the top is the driver's note of how "
                    "the chip is divided. It is written now and then left "
                    "alone."
                ),
                standard=(
                    "The GPU is drained and MIG mode enabled. These are the "
                    "parts no partition divides: the PCIe link to the host, "
                    "the power delivery and the heat sink, drawn across "
                    "every lane. NVIDIA's profile table has columns for "
                    "SMs, memory, cache and engines and none for watts. "
                    "The block above the lanes is the driver's MIG "
                    "configuration, lit because it is being written. It is "
                    "in no instance's data path. No instance exists yet, "
                    "so nothing can run."
                ),
                expert=(
                    "MIG mode on, GPU drained. Shared: PCIe, power, "
                    "thermals. Control block out of the data path. No GIs."
                ),
            ),
            camera=frame(*_STRIPS, "mig-config", pad=1.0),
            region_ids=[*_STRIPS, "mig-config"],
            layer_reveal=_SHARED,
            trace_cursor=1,
            duration_ms=28_000,
            photo_id="h100-card",
        ),
        TourStep(
            id="the-ledger-closes",
            title="Eight memory slices, seven compute slices, all assigned",
            script=L(
                novice=(
                    "Now the chip is cut. Its memory comes in eight equal "
                    "pieces and its calculating units in seven. The cut "
                    "cannot be made anywhere: NVIDIA allows a short list "
                    "of shapes at fixed positions. Three rows each get two "
                    "pieces of memory and two of compute. The last row "
                    "gets two pieces of memory and one of compute, so its "
                    "compute block is half as wide. Add the memory up: 20, "
                    "20, 20 and 20 gigabytes make 80, the whole chip. Add "
                    "the compute: 2, 2, 2 and 1 make 7. Nothing is left "
                    "over."
                ),
                standard=(
                    "The partition is written: three 2g.20gb instances at "
                    "memory-slice positions 0, 2 and 4, and one 1g.20gb at "
                    "position 6. Each lit pair is an instance's memory "
                    "slices and its SM slices, drawn to the widths in "
                    "NVIDIA's table. The ledger closes exactly: 2 + 2 + 2 "
                    "+ 2 is eight memory slices, 80 GB by the profile "
                    "names, and 2 + 2 + 2 + 1 is seven SM slices. Seven "
                    "1g.10gb instances, the usual example, would leave one "
                    "memory slice unusable."
                ),
                expert=(
                    "3x 2g.20gb @0/2/4 + 1g.20gb @6. Ledger 8/8 memory, "
                    "7/7 SM. 7x 1g.10gb strands a memory slice."
                ),
            ),
            camera=frame(*_SMS, *_MEMS, pad=2.0),
            region_ids=[*_SMS, *_MEMS],
            layer_reveal=_COMPUTE,
            trace_cursor=3,
            duration_ms=32_000,
        ),
        TourStep(
            id="seven-free-and-still-no",
            title="Seven slices free, and still no",
            script=L(
                novice=(
                    "Look at where each block of memory starts. That is "
                    "not a free choice. Every profile, meaning every "
                    "allowed size of instance, may start only at certain "
                    "of the eight positions. One of the larger profiles, "
                    "4g.40gb, which takes half the memory, may start "
                    "only at position 0. So picture this chip empty, with "
                    "one small 1g.10gb instance sitting at position 0. "
                    "Seven of the eight pieces of memory are free. Ask "
                    "for a 4g.40gb, which needs four, and the answer is "
                    "still no: its one starting place is taken. Put the "
                    "small instance at position 6 instead and both fit. "
                    "NVIDIA's guide says that creating and destroying "
                    "instances in different places can leave the free "
                    "space in pieces. In its own example NVIDIA's driver "
                    "puts a small instance at position 6. The first page "
                    "has a panel, Try a layout, where you can try any mix "
                    "both ways."
                ),
                standard=(
                    "Each memory block starts where its profile is "
                    "allowed to: 2g.20gb at position 0, 2 or 4, and "
                    "1g.20gb at 0, 2, 4 or 6. The 4g.40gb profile may "
                    "start only at position 0. So picture this GPU empty "
                    "except for one 1g.10gb instance at position 0. Seven "
                    "of eight memory slices are free, and a request for "
                    "4g.40gb is still refused, because its only start is "
                    "taken. With the small instance at position 6, both "
                    "fit. NVIDIA's guide says that as instances are "
                    "created and destroyed at different locations, "
                    "fragmentation can occur, and its A100 example shows "
                    "the driver itself placing a 1g instance at position "
                    "6. Try a layout, on the first page, runs any mix "
                    "both ways."
                ),
                expert=(
                    "Starts are fixed per profile; 4g.40gb only at 0. One "
                    "1g.10gb at 0 leaves 7/8 memory slices free and "
                    "4g.40gb refused; at 6, both fit. NVIDIA's A100 "
                    "example places the 1g at 6. See Try a layout."
                ),
            ),
            camera=frame(*_MEMS, pad=2.0),
            region_ids=[*_MEMS],
            layer_reveal=_COMPUTE,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="a-small-gpu-of-its-own",
            title="Each tenant sees a small GPU of its own",
            script=L(
                novice=(
                    "Four users start one job each. Look along the top "
                    "row. Reading left to right it has its own calculating "
                    "units, its own cache, which is a small fast store "
                    "that sits in front of the memory, its own memory, and "
                    "its own helpers for copying data and decoding video. "
                    "To the program running here this row is simply a GPU. "
                    "It cannot see the other rows and has no way to reach "
                    "into them. All four jobs fit inside their rows, so "
                    "all four get everything they ask for."
                ),
                standard=(
                    "Four tenants, one process each. This is instance 1 "
                    "end to end: two SM slices, two eighths of the L2 "
                    "cache, two memory slices, and two copy engines, "
                    "decoders and JPEG engines. NVIDIA describes the paths "
                    "through the memory system as separate and isolated "
                    "per instance, down to the cache banks and memory "
                    "controllers. Demand is 122, 150, 140 and 28 units "
                    "against instances of 200, 200, 200 and 100, so every "
                    "tenant is served in full, as it would be under "
                    "time-slicing."
                ),
                expert=(
                    "GI 1: 2/7 SM, 2/8 L2, 2/8 memory, 2 CE/NVDEC/JPEG. "
                    "All four demands met; counterfactual identical."
                ),
            ),
            camera=frame(*[f"{p}-i1" for p in _PARTS], *[f"{p}-i2" for p in _PARTS], pad=1.5),
            region_ids=[f"{p}-i1" for p in _PARTS],
            layer_reveal=_COMPUTE,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="cannot-borrow",
            title="The cost: idle slices next door cannot be lent",
            script=L(
                novice=(
                    "The user in the second row starts five jobs at once "
                    "and asks for two and a half times what that row can "
                    "do. The row works flat out and the rest waits. The "
                    "other three rows have room to spare, 30 percent of "
                    "the whole chip between them, and none of it can be "
                    "lent. That is the honest price of the walls. If the "
                    "four users were taking turns instead, the chip would "
                    "be fully used. But the greedy user's five jobs would "
                    "get five turns, and two of the other users would be "
                    "slowed down. Here, the other three rows do not change "
                    "at all."
                ),
                standard=(
                    "Instance 2's tenant launches five processes wanting "
                    "500 units against two SM slices. It delivers 200 and "
                    "queues 300, while the lit SM slices beside it hold "
                    "210 idle units: 30 percent of the GPU is stranded, "
                    "and this is the trace's long stage. The counterfactual "
                    "delivers all 700 units and strands nothing. It also "
                    "gives an equal share of time to each of eight "
                    "processes, five of them one tenant's, so tenants 1 "
                    "and 3 fall from 122 and 140 to 96. Under MIG the "
                    "neighbours deliver what they did a step ago."
                ),
                expert=(
                    "GI 2 at 500 of 200: 30% of the GPU stranded, "
                    "neighbours unchanged. Time-slicing: 700 delivered, "
                    "two neighbours cut to 96."
                ),
            ),
            camera=frame(*_SMS, "l2-i1", "l2-i4", pad=2.5),
            region_ids=_SMS,
            layer_reveal=_COMPUTE,
            trace_cursor=5,
            duration_ms=34_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next, the program running in instance 2 crashes. The "
                        "other three instances, 1, 3 and 4, have been delivering "
                        "122, 140 and 28 units of work. What do you think they "
                        "will deliver on the step where instance 2 crashes?"
                    ),
                    standard=(
                        "Instance 2's application now faults. Instances 1, 3 and 4 "
                        "were delivering 122, 140 and 28 units. What do they "
                        "deliver on the step of the fault?"
                    ),
                    expert=(
                        "GI 2 application fault: deliveries of GIs 1, 3, 4?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Nothing. A crash in one instance means the whole GPU has "
                            "to be reset, and that stops all four"
                        ),
                        standard=(
                            "Nothing: a fault in one instance resets the GPU for all "
                            "four"
                        ),
                        expert=(
                            "Zero: GPU-wide reset"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The same 122, 140 and 28 units as before. The crash stays "
                            "inside instance 2, and its neighbours are unchanged"
                        ),
                        standard=(
                            "122, 140 and 28 units, unchanged: the fault stays in "
                            "instance 2"
                        ),
                        expert=(
                            "Unchanged: fault contained"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "More than before. Instance 2 is now idle, so its share of "
                            "the GPU is handed to the other three"
                        ),
                        standard=(
                            "More than before: instance 2's idle slices are lent to "
                            "its neighbours"
                        ),
                        expert=(
                            "More: idle slices reassigned"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Instances 1, 3 and 4 go on delivering 122, 140 and 28 "
                        "units, exactly as they have on every step since they "
                        "started. The twin counts how many neighbours were "
                        "disturbed from what each one delivered, and the count is "
                        "zero. The map shows why. Each lane has its own computing "
                        "units, cache, memory and engines, and the only things "
                        "that cross between lanes carry power, heat and the link "
                        "to the server. If the GPU were shared by taking turns, "
                        "the twin models a fault that needs the whole GPU reset, "
                        "and all three neighbours stop. One limit remains: an "
                        "uncontained memory error still means emptying every "
                        "instance."
                    ),
                    standard=(
                        "The fault stays where it happened. "
                        "Instances 1, 3 and 4 deliver 122, 140 and 28 units, as on "
                        "every step since they started, and neighbours disturbed "
                        "is zero, computed from deliveries. Each lane has its own "
                        "SM slices, cache banks, memory slices and engines; the "
                        "only shapes crossing between lanes carry power, heat and "
                        "the host link. The counterfactual models a fault that "
                        "needs a GPU reset under time-slicing: three neighbours "
                        "stopped. One limit: an uncontained memory error still "
                        "means draining every instance."
                    ),
                    expert=(
                        "Contained. "
                        "GIs 1, 3, 4 unchanged: neighboursDisturbed 0, computed. "
                        "Counterfactual 3. Xid 95 still drains all GIs."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One instance faults; three are unchanged",
            script=L(
                novice=(
                    "The overloaded job crashes. The second row goes dark "
                    "and is outlined in red. Now look at the three rows "
                    "that are still lit. They are doing exactly what they "
                    "were doing before: the same work, the same parts in "
                    "use. The counter called neighbours disturbed reads "
                    "zero, as it has from the start. This is the whole "
                    "idea. The chip was cut in hardware, so each row has "
                    "its own calculating units, its own cache and its own "
                    "memory, and a failure in one row has nothing of "
                    "another row's to damage. The comparison column, for "
                    "taking turns, assumes the crash stops the whole chip "
                    "and shows all three other users stopped."
                ),
                standard=(
                    "Instance 2's application faults and its lane goes "
                    "dark. Instances 1, 3 and 4 deliver 122, 140 and 28 "
                    "units, as they have on every step since they "
                    "started, and light the same regions. Neighbours "
                    "disturbed is zero, and the engine computes it from "
                    "deliveries, not from a constant. The reason is on "
                    "the map: each lit lane has its own SM slices, cache "
                    "banks, memory slices and engines, and the only "
                    "shapes crossing between lanes carry power, heat and "
                    "the host link. The counterfactual models a fault "
                    "that needs a GPU reset under time-slicing, which "
                    "NVIDIA says has no fault isolation: three neighbours "
                    "stopped. One limit: an uncontained memory error "
                    "still means draining every instance."
                ),
                expert=(
                    "GI 2 faults. GIs 1, 3, 4 unchanged: "
                    "neighboursDisturbed 0, computed. Counterfactual 3. "
                    "Xid 95 still drains all GIs."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=_SURVIVORS,
            layer_reveal=_COMPUTE,
            trace_cursor=6,
            duration_ms=40_000,
        ),
        TourStep(
            id="what-the-walls-do-not-cover",
            title="What the walls do not cover",
            script=L(
                novice=(
                    "Stay on the same moment and look left again, at the "
                    "three strips every row shares. The cut does not "
                    "divide these. There is one supply of electricity and "
                    "one cooler for the whole chip, and NVIDIA's guide "
                    "gives no separate allowance of either to each row. "
                    "This tour's story shows one power figure for the whole "
                    "chip and leaves heat and power out of it. A separate "
                    "scenario, A heavy kernel next door, shows one busy row "
                    "slowing the others. It is "
                    "also worth knowing that the cut is fixed. To change "
                    "the shape of a row, the jobs in the rows involved "
                    "have to stop first."
                ),
                standard=(
                    "The same step, the shared side. MIG isolates compute, "
                    "cache, memory and engines; it does not divide the "
                    "PCIe link, the power budget or the heat sink, and "
                    "NVIDIA's guide documents no per-instance share of "
                    "them. This trace carries one wattage for the GPU and "
                    "couples no instance to another through it; the "
                    "scenario \"A heavy kernel next door\" does, on "
                    "estimates. Two more "
                    "limits: the geometry is static, since instances must "
                    "be idle to be re-cut, and on an H100 the partition "
                    "is not kept across a reboot."
                ),
                expert=(
                    "Shared and undivided: PCIe, power, thermals; no "
                    "published per-GI share (see shared-power-cap). Static geometry; not "
                    "persistent across reboot on Hopper."
                ),
            ),
            camera=frame(*_STRIPS, "sm-i1", "sm-i4", pad=1.5),
            region_ids=_STRIPS,
            layer_reveal=_COMPUTE,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="four-again",
            title="Four instances serving again",
            script=L(
                novice=(
                    "The second user starts their job again in the same "
                    "row. The row was never taken away, so nothing about "
                    "the chip had to be changed, and the other three "
                    "users were never interrupted. That is what MIG "
                    "offers: users who cannot slow or stop one another. "
                    "What it costs is spare room that cannot be shared "
                    "and a cut that is slow to change. Taking turns "
                    "offers the opposite bargain. Neither is better "
                    "everywhere. The choice depends on whether the users "
                    "trust each other."
                ),
                standard=(
                    "The application restarts inside instance 2, which "
                    "outlived its fault, and the four instances are back "
                    "at the running step's demand. Across the trace, "
                    "neighbours disturbed was zero under MIG and two then "
                    "three under time-slicing; the ledger stayed at eight "
                    "of eight and seven of seven; and the peak cost was "
                    "30 percent of the GPU stranded. MIG is for tenants "
                    "who need a fixed share and cannot trust each other. "
                    "Time-slicing is for tenants who would sooner have "
                    "the idle capacity."
                ),
                expert=(
                    "GI 2 restarts in place. MIG disturbed 0 throughout; "
                    "time-slicing 2 then 3; peak 30% stranded."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SHARED,
            trace_cursor=8,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="mig-tour",
        title="Inside Multi-Instance GPU: one GPU cut into four",
        intro=L(
            novice=(
                "A guided walk through one graphics chip as it is cut into "
                "four smaller ones, put to work, overloaded in one part and "
                "then broken there, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one H100 while it is partitioned, "
                "loaded, saturated in one instance and faulted there. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated MIG isolation walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: GpuAnatomy) -> TourResponse:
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
