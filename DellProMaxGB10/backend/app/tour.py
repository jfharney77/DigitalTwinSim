"""The narrated tour of the Dell Pro Max with GB10 pair — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the two-unit map, from the parts you can touch
(adapter, drive) through the chip and its one memory pool to the thing the
product's claim rests on, the ports and the single cable between them. Each
beat pins the trace at the step that makes the same claim. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``two-boxes-one-node``: the model one box refused is
resident across both, joined by one cable and no switch.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what you reach from outside: the power adapters and the drives
    1  each unit's chip and its one memory pool
    2  the link: both ConnectX-7 adapters and the cable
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
from .models import PairAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "two-boxes-one-node"

_OUTSIDE = 0
_CHIP = 1
_LINK = 2


def layer_map(anatomy: PairAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"nic", "cable"}:
            layers[region.id] = _LINK
        elif region.kind in {"cpu", "gpu", "memory"}:
            layers[region.id] = _CHIP
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: PairAnatomy) -> Tour:
    """The Pro Max with GB10 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-box-on-a-desk",
            title="One small box, and a second not yet connected",
            script=L(
                novice=(
                    "This is the Dell Pro Max with GB10, a computer about "
                    "the size of a thick paperback, made for running AI "
                    "models on a desk. We are looking at a map of its "
                    "insides, not a photograph. The map shows two boxes, "
                    "left and right, exact mirror images, with a thin line "
                    "between them. For now only the left one matters. The "
                    "question this tour answers is what you do when an AI "
                    "model is too big for one box. Everything is switched "
                    "off."
                ),
                standard=(
                    "The Dell Pro Max with GB10, drawn as a block map: two "
                    "identical units, mirror images, and one cable between "
                    "their ConnectX-7 adapters. Each unit has a GB10 chip, "
                    "one 128 GB memory pool, a drive and its own power "
                    "adapter. The tour starts with the left unit alone and "
                    "asks what happens when a model does not fit in it. "
                    "Both are dark."
                ),
                expert=(
                    "GB10 pair map: two mirrored units, one cable between "
                    "ConnectX-7 ports. Start with unit A alone. Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-pool-in-one-box",
            title="One memory pool, shared by CPU and GPU",
            script=L(
                novice=(
                    "The left box is on and its software has started. Look "
                    "at the wide block across the top: that is its memory, "
                    "128 gigabytes. Below it are the two halves of one "
                    "chip, an ordinary processor on the left and an AI "
                    "processor on the right. In most computers the AI "
                    "processor has its own small memory and a model must "
                    "fit in that. Here both halves share the whole 128 "
                    "gigabytes, which is why the memory is drawn across "
                    "both. Notice also where it stops: at the edge of the "
                    "box."
                ),
                standard=(
                    "Unit A has booted DGX OS. Its memory is one pool: "
                    "128 GB of LPDDR5X at about 273 GB/s, shared by the "
                    "20 Arm cores and the Blackwell GPU of a single GB10 "
                    "chip, so a model has the whole pool to fit in and "
                    "nothing is copied to a graphics card. The pool is "
                    "drawn spanning the CPU and the GPU, and stopping at "
                    "the box wall. One unit, one address space."
                ),
                expert=(
                    "Unit A booted. 128 GB unified LPDDR5X, 273 GB/s, one "
                    "SoC, one address space. Pool ends at the box."
                ),
            ),
            camera=frame("memory-a", "cpu-a", "gpu-a"),
            region_ids=["memory-a", "cpu-a", "gpu-a"],
            layer_reveal=_CHIP,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-model-that-fits",
            title="A model that fits runs in one box",
            script=L(
                novice=(
                    "A model of 60 gigabytes has been loaded, and it fits "
                    "easily. Answers stream out at about 55 word-pieces a "
                    "second, faster than you can read. For each one the AI "
                    "processor reads part of the model out of memory, and "
                    "how quickly memory can supply it sets the speed. "
                    "Everything happens inside this box. The network "
                    "sockets on its back are empty. Remember the 55; we "
                    "will compare against it."
                ),
                standard=(
                    "A 60 GB model (illustrative) is resident and decoding "
                    "at about 55 tokens per second. Each token reads about "
                    "3 GB from memory, so the rate is set by memory "
                    "bandwidth, not by the GPU's arithmetic. Nothing "
                    "leaves the box: the QSFP ports are empty and the "
                    "cable counter reads zero. This is the baseline for "
                    "what follows."
                ),
                expert=(
                    "60 GB model, one unit, ~55 tok/s, memory-bound. No "
                    "cable traffic. Baseline."
                ),
            ),
            camera=frame("memory-a", "cpu-a", "gpu-a"),
            region_ids=["memory-a", "gpu-a"],
            layer_reveal=_CHIP,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-model-that-does-not",
            title="A larger model is refused",
            script=L(
                novice=(
                    "Now a bigger model is asked for: 141 gigabytes. The "
                    "box checks before loading, and refuses. 141 does not "
                    "go into 128. There is no trick for this inside one "
                    "box. A model that does not fit in memory cannot be "
                    "squeezed, and running it from the drive would be far "
                    "too slow to use. The memory block is lit because it "
                    "was checked, and it is empty."
                ),
                standard=(
                    "A 141 GB model (illustrative: 235 billion parameters "
                    "at about 4.8 bits each) is requested, and the fit "
                    "check fails: 141 GB plus an 8 GB reserve is more than "
                    "128. The engine computes that refusal; it is not "
                    "scripted. Nothing is read and nothing is resident. "
                    "Unified memory made the pool large, not elastic."
                ),
                expert="141 GB requested: 141 + 8 > 128. Refused; nothing read.",
            ),
            camera=frame("memory-a", "cpu-a", "gpu-a"),
            region_ids=["memory-a"],
            layer_reveal=_CHIP,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-cable-not-a-switch",
            title="One cable, port to port, and no switch",
            script=L(
                novice=(
                    "A second box has been set beside the first and "
                    "switched on, and one short cable now joins them, "
                    "plugged straight from a socket on one into a socket "
                    "on the other. Look at the gap between the boxes on "
                    "the map: the cable is the only thing in it. In a data "
                    "center there would be a switch here, a separate "
                    "device that directs traffic. With two machines there "
                    "is nothing to direct. When the two ends agree on a "
                    "speed, the memory counter jumps from 128 to 256 "
                    "gigabytes. The counter beside it says two memories, "
                    "not one."
                ),
                standard=(
                    "The second unit is up and the link has trained: one "
                    "passive QSFP cable, ConnectX-7 to ConnectX-7, at up "
                    "to 200 Gb/s, with nothing else in the gap. Dell's "
                    "configuration page says one port is needed to connect "
                    "another unit. At this step memoryPoolGb goes from 128 "
                    "to 256 and switchesBetweenUnits is still zero. "
                    "addressSpaces reads 2: the cable pools capacity, and "
                    "each box still addresses only its own memory."
                ),
                expert=(
                    "Direct QSFP DAC, 200 Gb/s, no switch. Link up: pool "
                    "128 → 256, address spaces 2."
                ),
            ),
            camera=frame("nic-a", "cable", "nic-b"),
            region_ids=["nic-a", "cable", "nic-b"],
            layer_reveal=_LINK,
            trace_cursor=7,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The two boxes are now joined by the cable, and together they "
                        "have 256 GB of memory. The big AI model takes 141 GB, which is "
                        "too much for one box. How do you think the model is put into the "
                        "two boxes?"
                    ),
                    standard=(
                        "The pair now has 256 GB between two units, and the 141 GB model "
                        "is requested again. How does the model get into two boxes?"
                    ),
                    expert=(
                        "141 GB model, 256 GB pair: how is it placed?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It is loaded as one piece, because the two boxes now behave as "
                            "one big memory"
                        ),
                        standard=(
                            "It loads as one piece into a single 256 GB memory that spans "
                            "both units"
                        ),
                        expert=(
                            "One image in a merged 256 GB space"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It all stays in the first box's storage, and the second box only "
                            "lends memory when a piece is needed"
                        ),
                        standard=(
                            "It stays on the first unit, which borrows the second unit's "
                            "memory over the cable as it runs"
                        ),
                        expert=(
                            "First unit pages into remote memory"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It is cut in two by its layers. About half stays in the first "
                            "box and the other half is sent over the cable once"
                        ),
                        standard=(
                            "It is split by layer: about half stays in the first unit and the "
                            "other half crosses the cable once"
                        ),
                        expert=(
                            "Split by layer; half crosses once"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The model now passes the check against 256 GB and is divided by "
                        "its layers: 71 GB in the first box and 70 GB in the second. The "
                        "second box's half travels over the cable one time. That transfer "
                        "is held back by the speed of the drive the model is read from, "
                        "which makes this the longest stage. The two boxes still have two "
                        "separate memories, and the counter for those reads two."
                    ),
                    standard=(
                        "The model passes the check against 256 GB and is split by layer: "
                        "71 GB in the first unit, 70 GB in the second. The second unit's "
                        "half crosses the cable once, limited by the drive it is read "
                        "from, which makes this the longest stage. The address-space "
                        "counter still reads two."
                    ),
                    expert=(
                        "Split by layer, 71 GB and 70 GB. The second half crosses once, "
                        "drive-limited: the longest stage. Address spaces: two."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Two boxes, one node",
            script=L(
                novice=(
                    "This is the moment the pair exists for. The model one "
                    "box refused is now loaded: 71 gigabytes in the left "
                    "box and 70 in the right. A model is built in layers, "
                    "and the software has put the first layers on the left "
                    "and the rest on the right. To get there, the right "
                    "box's half was sent across the cable, once. It is the "
                    "slowest step in the story, about three quarters of a "
                    "minute. Dell calls the result a single node, and from "
                    "outside it behaves like one. From inside it is still "
                    "two computers: two memories, one cable, and no switch "
                    "between them."
                ),
                standard=(
                    "The signature moment. The 141 GB model now passes the "
                    "check against 256 GB and is split by layer: 71 GB in "
                    "the first unit, 70 GB in the second. The second "
                    "unit's half crosses the cable once, limited by the "
                    "drive it is read from, and that makes this the "
                    "longest stage. Dell describes two linked units as a "
                    "single node for models up to 400 billion parameters; "
                    "that is Dell's claim, and it holds at about 4 bits "
                    "per weight. The switch counter reads zero, and the "
                    "address-space counter reads two."
                ),
                expert=(
                    "141 GB resident as 71 / 70 across two units; 70 GB "
                    "over the cable once. Zero switches, two address "
                    "spaces. Max dwell."
                ),
            ),
            camera=frame("memory-a", "memory-b", "nic-a", "cable", "nic-b"),
            region_ids=["memory-a", "memory-b", "nic-a", "cable", "nic-b"],
            layer_reveal=_LINK,
            trace_cursor=8,
            duration_ms=36_000,
        ),
        TourStep(
            id="every-token-crosses",
            title="Every token crosses the cable, and the cable is not the problem",
            script=L(
                novice=(
                    "The answer streams out, and here is the price. For "
                    "each word-piece, the left box does its half, the "
                    "result crosses the cable, the right box does its "
                    "half, and the finished piece comes back. The boxes "
                    "take turns, so two boxes do not make one answer "
                    "faster. And this model is bigger, so each piece means "
                    "more reading from memory. The speed is about 13 a "
                    "second, where the smaller model gave 55. The "
                    "surprise is the cable: what crosses it each time is "
                    "tiny, and it sits almost empty. Memory sets the pace."
                ),
                standard=(
                    "Decode on the pair: about 13.5 tokens per second "
                    "(illustrative) against 55 for the model that fitted. "
                    "Each token reads about 6 GB in the first unit, sends "
                    "16 kB of activations across, reads about 6 GB in the "
                    "second, and returns the result. Of roughly 74 ms per "
                    "token, 73 are memory reads and 1 is the two "
                    "crossings. The halves run in turn, so the second box "
                    "adds capacity and no speed for one stream, and the "
                    "200 Gb/s cable carries about 0.003 Gb/s."
                ),
                expert=(
                    "Pair decode ~13.5 tok/s vs ~55. 73 ms memory, 1 ms "
                    "crossings, 32 kB per token. Sequential halves."
                ),
            ),
            camera=frame("gpu-a", "memory-a", "nic-a", "cable", "nic-b", "memory-b", "gpu-b"),
            region_ids=["gpu-a", "memory-a", "nic-a", "cable", "nic-b", "memory-b", "gpu-b"],
            layer_reveal=_LINK,
            trace_cursor=10,
            duration_ms=34_000,
        ),
        TourStep(
            id="an-hour-later",
            title="An hour later, still two boxes and no switch",
            script=L(
                novice=(
                    "An hour of answers later, nothing has moved. Each "
                    "half of the model is where it was put, the answers "
                    "come at the same speed, and the count of switches "
                    "between the boxes still reads zero. The pair runs a "
                    "model that one box could not run at all, and runs it "
                    "more slowly than one box runs a model that fits. If "
                    "your model fits in one box, use one box. The second "
                    "is for the model that does not."
                ),
                standard=(
                    "An hour on: the same 71 / 70 GB split, the same token "
                    "rate, 70 GB carried by the cable once and kilobytes "
                    "per token since. Two units, two address spaces, "
                    "256 GB pooled, zero switches. The pair holds what one "
                    "unit refused and pays in tokens per second; for a "
                    "model that fits, one unit is faster."
                ),
                expert="Steady: 71/70 split, 13.5 tok/s, 2 address spaces, 0 switches.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=11,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="promax-gb10-tour",
        title="One box, then two on one cable",
        intro=L(
            novice=(
                "A guided walk through one small AI computer running a "
                "model, being refused a bigger one, and then running it "
                "with a second box cabled on. It is narrated beat by beat. "
                "Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk from one GB10 unit running a model that "
                "fits to two units on one cable running one that does not. "
                "Watch it play, or pause and explore; Resume tour brings "
                "the camera back."
            ),
            expert="Narrated single-unit-to-pair walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PairAnatomy) -> TourResponse:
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
