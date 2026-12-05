"""The narrated tour of the PowerEdge XE9780: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the server map, peel it from the parts reachable
from outside to the host and the baseboard's switches and SuperNICs and,
last, the eight GPUs, pin the power-on trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``network-on-the-gpu-board``: eight scale-out ports
come up, and every one of them is on the HGX baseboard, so no PCIe slot
carries GPU networking. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; the trace index named in
each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you reach from outside: drives, fans, power supplies, iDRAC,
       card slots, OSFP cages
    1  under the lid: the Xeon host, the NVLink switches, the SuperNICs
    2  the eight GPUs under their heatsinks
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
SIGNATURE_STEP_ID = "network-on-the-gpu-board"

_OUTSIDE = 0
_LID_OFF = 1
_GPU_FIELD = 2

_GPUS = [f"gpu-g{i}" for i in range(1, 9)]
_NICS = [f"supernic-g{i}" for i in range(1, 9)]
_PORTS = [f"port-g{i}" for i in range(1, 9)]
_SLOTS = [f"slot-{i}" for i in range(1, 5)]
_GPU_FANS = ["gpu-fans-a", "gpu-fans-b", "gpu-fans-c"]


def layer_map(anatomy: NodeAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "gpu":
            layers[region.id] = _GPU_FIELD
        elif region.kind in {"compute", "nvswitch", "supernic"}:
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: NodeAnatomy) -> Tour:
    """The XE9780 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="ten-units-of-air",
            title="Eight GPUs, cooled by air alone",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XE9780, a server built for "
                    "artificial intelligence, drawn as a map in three bands. "
                    "The top band is an ordinary computer. The middle band "
                    "is the board that holds eight AI chips. The bottom band "
                    "is twelve power supplies. The whole machine is about 44 "
                    "centimetres tall, the space of ten ordinary servers, "
                    "because it is cooled only by fans and needs room for "
                    "air. It is sitting in its rack with its cables plugged "
                    "in, and it is still dark."
                ),
                standard=(
                    "This is the Dell PowerEdge XE9780 as a logical map in "
                    "three bands: the Xeon 6 host on top, the NVIDIA HGX "
                    "B300 GPU tray in the middle, twelve 3,200 W power "
                    "supplies below. The chassis is 439.5 mm tall, a 10U "
                    "space, and air cooled; the XE9780L puts the same "
                    "baseboard in 3 OU with liquid. The drawing shows what "
                    "connects to what, and does not claim where each part "
                    "sits in the sheet metal. Racked, cabled, dark."
                ),
                expert=(
                    "XE9780 logical map: host band, HGX B300 tray, 12 PSUs. "
                    "439.5 mm, air. XE9780L is 3 OU DLC. Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="host-and-four-slots",
            title="The host boots, and counts four card slots",
            script=L(
                novice=(
                    "We lift the lid on the top band. The ordinary computer "
                    "starts first: two Intel Xeon processors and 32 memory "
                    "sticks. It checks itself and takes a roll call of "
                    "everything attached. On the right are its expansion "
                    "slots, where add-in cards go. There are four. The "
                    "older version of this same machine has up to twelve, "
                    "and eight of those were there to hold one network card "
                    "for each AI chip. Those eight slots are gone here, and "
                    "the tour is about where their job went."
                ),
                standard=(
                    "With the lid off, the host boots first: two Intel Xeon "
                    "6 processors and 32 DDR5 RDIMMs run POST (power-on "
                    "self-test), train memory and enumerate PCIe. At the "
                    "right are the card slots. Dell lists four Gen5 x16 "
                    "slots on a B300 build and up to twelve on a B200 build "
                    "of this chassis. Eight fewer slots, and eight network "
                    "ports that now live somewhere else. Reading the "
                    "missing eight as the per-GPU NIC slots is this twin's "
                    "inference."
                ),
                expert=(
                    "Dual Xeon 6 POST, 32 RDIMM. Host card slots: 4 on "
                    "B300, up to 12 on B200. 12 - 4 = 8."
                ),
            ),
            camera=frame("host-cpus", *_SLOTS),
            region_ids=["host-cpus", *_SLOTS],
            layer_reveal=_LID_OFF,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="air-before-power",
            title="Air before power",
            script=L(
                novice=(
                    "Down to the middle band, at its left edge: the fans for "
                    "the AI chips, fifteen of them, drawn as three groups of "
                    "five. Before the AI chips get any electricity, the "
                    "management computer spins these fans up and checks "
                    "each one. The eight chips will give off about as much "
                    "heat as eight small electric heaters, and moving air is "
                    "the only thing that carries it away. So the order is "
                    "air first, then power. The fans use real electricity "
                    "of their own, and more as they speed up."
                ),
                standard=(
                    "At the left of the GPU tray, the fifteen hot-swap GPU "
                    "fans, drawn as three banks of five. iDRAC10 brings "
                    "them up and reads a speed from each before the tray "
                    "is released: eight 1,100 W GPUs will put about 8.8 kW "
                    "into this band, and air is the only coolant. Fans draw "
                    "about 400 W at this point (illustrative; Dell "
                    "publishes fan counts, not fan power). The order is "
                    "this twin's reading of a sensible sequence, not a "
                    "published interlock."
                ),
                expert=(
                    "15 GPU fans up and tach-verified before tray power. "
                    "~400 W (illustrative). Sequence is the twin's reading."
                ),
            ),
            camera=frame(*_GPU_FANS, "gpu-g1", "gpu-g5"),
            region_ids=_GPU_FANS,
            layer_reveal=_LID_OFF,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="tray-wakes-as-one",
            title="The GPU tray wakes as one board",
            script=L(
                novice=(
                    "Now we look under the heatsinks at the eight AI chips. "
                    "Their board gets power, and this is the slowest step "
                    "of the start-up, so the timeline lingers. Each chip "
                    "tunes its stacked memory, and when they finish each "
                    "has 270 gigabytes ready: 2,160 gigabytes in one box. "
                    "Look to the right of the chips. Eight smaller blocks "
                    "have lit up with them. Those are the network chips, "
                    "and they wake in the same step because they are part "
                    "of this same board. Power jumps to more than eight "
                    "kilowatts."
                ),
                standard=(
                    "Under the heatsinks, the eight Blackwell Ultra GPUs. "
                    "The HGX B300 tray wakes as a unit: the GPUs come out "
                    "of reset in lockstep and train HBM3E, the longest "
                    "stage in the trace, and the eight ConnectX-8 SuperNICs "
                    "on the same baseboard power up with them. 8 x 270 GB "
                    "= 2,160 GB comes online, using Dell's per-GPU figure. "
                    "Draw reaches about 8.4 kW (illustrative). One board "
                    "to wake is also one board to service: that is the "
                    "cost of putting the network here."
                ),
                expert=(
                    "Tray up as a unit: 8x HBM3E train (max dwell), 2,160 "
                    "GB, CX-8 powered with the GPUs. ~8.4 kW "
                    "(illustrative)."
                ),
            ),
            camera=frame(*_GPUS, *_NICS),
            region_ids=[*_GPUS, *_NICS],
            layer_reveal=_GPU_FIELD,
            trace_cursor=4,
            duration_ms=34_000,
        ),
        TourStep(
            id="nvlink-inside-the-tray",
            title="NVLink joins eight, and stops there",
            script=L(
                novice=(
                    "The eight AI chips now connect to each other through "
                    "the tall strip of switch chips beside them, over a "
                    "private link called NVLink. The counter goes from zero "
                    "to eight in one move, and software can now treat the "
                    "eight almost as one. This group never grows past "
                    "eight, however many servers you buy. To work with "
                    "chips in other servers, each chip needs its own road "
                    "out of the box. That road is the next stop."
                ),
                standard=(
                    "The NVLink switches on the baseboard train and join "
                    "the eight GPUs into one domain: 0 to 8 at once, at "
                    "1.8 TB/s per GPU by NVIDIA's figure. The domain stops "
                    "at eight, which is the XE9680 twin's whole subject. "
                    "Traffic to any ninth GPU has to leave the tray, and "
                    "on this generation the way out is on the same board."
                ),
                expert=(
                    "NVLink 5 domain of 8, atomic, 1.8 TB/s per GPU "
                    "(NVIDIA). Tray-bounded."
                ),
            ),
            camera=frame(*_GPUS, "nvswitch"),
            region_ids=[*_GPUS, "nvswitch"],
            layer_reveal=_GPU_FIELD,
            trace_cursor=5,
            duration_ms=26_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The eight graphics processors are joined together inside "
                        "the tray. Next, each one needs a connection to the network "
                        "outside the server. This server has four slots for add-in "
                        "cards. How many of those slots will the graphics "
                        "processors' network connections use?"
                    ),
                    standard=(
                        "The NVLink domain is up and stops at eight. The eight GPU "
                        "fabric ports are about to train. How many of the four PCIe "
                        "card slots will GPU networking use?"
                    ),
                    expert=(
                        "Fabric ports about to train. PCIe slots used for GPU "
                        "networking?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "All four slots, with each network card shared between two "
                            "graphics processors"
                        ),
                        standard=(
                            "All four slots, each card carrying two GPUs"
                        ),
                        expert=(
                            "All four, two GPUs per card"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None of the card slots: each graphics processor leaves "
                            "through its own network adapter and socket on the same "
                            "board"
                        ),
                        standard=(
                            "None of the slots: each GPU leaves through its own "
                            "SuperNIC and OSFP cage on the baseboard"
                        ),
                        expert=(
                            "None; on-board SuperNIC and OSFP per GPU"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One slot, holding a single card that all eight graphics "
                            "processors share"
                        ),
                        standard=(
                            "One slot, holding an uplink card the eight GPUs share"
                        ),
                        expert=(
                            "One shared uplink card"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Each graphics processor's way out is short and stays on "
                        "the GPU board: the processor, its own ConnectX-8 network "
                        "adapter, and its own OSFP socket for the cable. NVIDIA "
                        "builds one adapter per graphics processor onto the board, "
                        "and Dell lists the eight built-in sockets as standard. No "
                        "card slot is on any of those paths, so the counter of "
                        "slots used for GPU networking reads 0. The price is that "
                        "the adapter cannot be chosen and a network fault means "
                        "servicing the GPU tray."
                    ),
                    standard=(
                        "No card slot is on any GPU's path out of the server. "
                        "Each GPU's way out is GPU, its own ConnectX-8 SuperNIC, "
                        "its own OSFP cage, all on the HGX baseboard: NVIDIA "
                        "integrates the SuperNICs one per GPU, and Dell lists the "
                        "eight embedded cages as the B300 default. No card slot is "
                        "on any of those paths, so PCIe slots used for GPU "
                        "networking reads 0. The trade: the NIC is fixed and a NIC "
                        "fault means servicing the GPU tray."
                    ),
                    expert=(
                        "GPU, its ConnectX-8, its OSFP cage, all on the HGX "
                        "baseboard, one per GPU. No slot on any path: PCIe slots "
                        "used for GPU networking reads 0. NIC fixed; faults are "
                        "tray service."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The network leaves from the GPU board",
            script=L(
                novice=(
                    "This is the most important moment in the tour. Eight "
                    "network connections come up, one for each AI chip. "
                    "Follow one of the lines: it runs from an AI chip to "
                    "its network chip, and on to a cable socket, and all "
                    "three are in this middle band, on the same board. The "
                    "line never goes up to the expansion slots in the top "
                    "band. In the older design this job took eight "
                    "separate cards in eight slots. Here the counter for "
                    "slots used reads zero, and it has read zero since the "
                    "start. The price is that the network chip is no "
                    "longer something you pick. It comes with the board."
                ),
                standard=(
                    "This is the idea the server is built around. The eight "
                    "OSFP cages on the GPU tray train to the leaf switch, "
                    "and GPU fabric ports up goes from 0 to 8. Each GPU's "
                    "way out is GPU, its own ConnectX-8 SuperNIC, its own "
                    "OSFP cage, all on the HGX baseboard: NVIDIA integrates "
                    "the SuperNICs one per GPU, and Dell lists the eight "
                    "embedded cages as the B300 default. No card slot is "
                    "on any of those paths, so PCIe slots used for GPU "
                    "networking reads 0. The trade is honest: the NIC is "
                    "fixed, the port count is fixed, and a NIC fault means "
                    "servicing the GPU tray. The network is on the GPU "
                    "board."
                ),
                expert=(
                    "8 on-board CX-8 OSFP ports up, 1:1 with GPUs; path is "
                    "GPU, SuperNIC, cage on one baseboard. Slots for GPU "
                    "fabric = 0. NIC fixed by the board."
                ),
            ),
            camera=frame(*_NICS, *_PORTS, "gpu-g4", "gpu-g8"),
            region_ids=[*_NICS, *_PORTS],
            layer_reveal=_GPU_FIELD,
            trace_cursor=6,
            duration_ms=44_000,
        ),
        TourStep(
            id="what-air-costs",
            title="In service, and what the air costs",
            script=L(
                novice=(
                    "The lid goes back on. The server passes its health "
                    "checks and joins a cluster, drawing about thirteen "
                    "kilowatts in this illustrative timeline. About one and "
                    "a half of those kilowatts go to the fans alone. That, "
                    "and the height of ten ordinary servers, is what it "
                    "costs to cool eight chips like these with air. The "
                    "liquid-cooled version of this machine is less than a "
                    "third as tall. Look at the counters one last time: "
                    "eight chips joined, eight network ports up, and zero "
                    "expansion slots used to connect them."
                ),
                standard=(
                    "Reassembled and in service: burn-in exercises every "
                    "GPU, the NVLink domain and all eight on-board ports, "
                    "then the server joins the scheduler at about 13 kW, "
                    "about 1.6 kW of it fans (both illustrative). That "
                    "share, and a 10U space, is the price of air; the 3 OU "
                    "XE9780L is the same board with liquid. The peak stays "
                    "under 19.2 kW, one bank of six supplies. Final "
                    "counters: 8 GPUs in the domain, 8 fabric ports up, 0 "
                    "PCIe slots used for GPU networking."
                ),
                expert=(
                    "Burn-in, scheduler, ~13 kW, ~12% fans (illustrative). "
                    "8 in domain, 8 ports, 0 slots for GPU fabric."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="xe9780-tour",
        title="Inside an XE9780, as it wakes",
        intro=L(
            novice=(
                "A guided walk through the server as it starts up, narrated "
                "beat by beat. Sit back and watch, or pause and click anything "
                "to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the air-cooled 8-GPU server while it "
                "powers on. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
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
