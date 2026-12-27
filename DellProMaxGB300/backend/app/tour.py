"""The narrated tour of the Dell Pro Max with GB300 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats that
move a camera over the workstation's block map, peel it from the parts you
can reach from outside (supply, cooling, the PCIe row) to the superchip and,
last, the abstraction the superchip creates — one coherent address space —
pin the trace at the moments that carry the story, and narrate each one. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``one-address-space``: the model, larger than the
GPU's HBM, is mapped once across both memories and nothing is copied. Every
claim the scripts make is one the engine, the anatomy or the tests already
make; each beat's ``trace_cursor`` is the step whose description says the
same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what you reach from outside: PSU, liquid loop, the PCIe row
    1  the superchip: Grace, Blackwell Ultra, both memories, NVLink-C2C
    2  the one coherent address space the superchip creates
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
from .models import DeskAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "one-address-space"

_OUTSIDE = 0
_SUPERCHIP = 1
_ADDRESS_SPACE = 2


def layer_map(anatomy: DeskAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "addressspace":
            layers[region.id] = _ADDRESS_SPACE
        elif region.kind in {"cpu", "gpu", "cpumemory", "gpumemory", "c2c"}:
            layers[region.id] = _SUPERCHIP
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: DeskAnatomy) -> Tour:
    """The Pro Max with GB300 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-tower-by-the-desk",
            title="A data center superchip beside a desk",
            script=L(
                novice=(
                    "This is the Dell Pro Max with GB300, a computer that sits "
                    "on the floor beside a desk. We are looking at a map of its "
                    "insides rather than a photograph. Across the top is "
                    "something you cannot touch: one shared space of memory. "
                    "Beneath it are the two chips and their two memories, and "
                    "along the bottom are the parts every PC has, drives, a "
                    "graphics card, a network card, a power supply. The "
                    "question this machine answers is how to run an AI model "
                    "that is too big for the AI chip's own memory, without "
                    "copying it back and forth. It is plugged in and dark."
                ),
                standard=(
                    "The Dell Pro Max with GB300, drawn as a block map rather "
                    "than a photograph. Across the top, one coherent address "
                    "space; beneath it, 496 GB of LPDDR5X over the Grace CPU "
                    "and 252 GB of HBM3e over the Blackwell Ultra GPU, with "
                    "NVLink-C2C between the chips; along the bottom, the PCIe "
                    "row, the liquid loop and the 1,600 W supply. The question "
                    "it answers: how to run a model bigger than the GPU's "
                    "memory without copying it. It is dark."
                ),
                expert=(
                    "Pro Max GB300 block map: address space over LPDDR5X + "
                    "HBM3e over Grace + Blackwell Ultra, C2C between, PCIe "
                    "row below. Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="power-and-the-loop",
            title="Power first, then coolant",
            script=L(
                novice=(
                    "The power button. The supply at the bottom left can "
                    "hand up to 1,600 watts to the parts inside, and takes "
                    "more than that from the wall. That is more than an "
                    "ordinary North American 15 amp circuit should carry for "
                    "hours, so NVIDIA asks for a 20 amp one. The first thing "
                    "the supply runs is "
                    "the pump of the liquid cooling loop on the right, so the "
                    "coolant is moving before the chips start making heat. "
                    "Dell calls the loop MaxCool and says it moves heat up to "
                    "five times more efficiently; that figure is Dell's."
                ),
                standard=(
                    "The 1,600 W supply energizes. That is its output; flat "
                    "out it takes about 1,740 W from the wall, over what a 15 A, "
                    "120 V circuit carries continuously, so NVIDIA asks for a "
                    "20 A circuit. The first load is the "
                    "pump of Dell's MaxCool liquid loop, so coolant moves "
                    "before the superchip draws real power. Dell claims the "
                    "loop removes heat up to five times more efficiently; "
                    "that is Dell's figure."
                ),
                expert=(
                    "1,600 W output, about 1,739 W from the wall (20 A "
                    "circuit); MaxCool pump ahead of silicon. Five-times claim "
                    "is Dell's."
                ),
            ),
            camera=frame("psu", "maxcool"),
            region_ids=["psu", "maxcool"],
            layer_reveal=_OUTSIDE,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="two-memories-one-link",
            title="Two memories and the link between them",
            script=L(
                novice=(
                    "Now we look inside the chip package. On the left is the "
                    "Grace CPU, a 72-core processor, with a big bank of memory "
                    "above it: 496 gigabytes. On the right is the Blackwell "
                    "Ultra GPU, the AI chip, with a smaller bank above it: "
                    "252 gigabytes, but about eighteen times faster. Notice "
                    "the fast bank is drawn smaller, because it is smaller. "
                    "Between the chips is a short link called NVLink-C2C. "
                    "When the firmware finishes testing all of this, the AI "
                    "chip can reach both banks, 748 gigabytes, as one."
                ),
                standard=(
                    "Inside the package: the 72-core Grace CPU under 496 GB "
                    "of LPDDR5X (396 GB/s), and the Blackwell Ultra GPU under "
                    "252 GB of HBM3e (7.1 TB/s). The memories are drawn in "
                    "proportion to capacity: the fast pool is the small one. "
                    "Between the chips sits NVLink-C2C, 900 GB/s and "
                    "cache-coherent. When firmware finishes training all of "
                    "it, the GPU can address 748 GB, both pools, before any "
                    "model exists."
                ),
                expert=(
                    "Grace + 496 GB LPDDR5X, Blackwell Ultra + 252 GB HBM3e, "
                    "C2C 900 GB/s coherent. Post-POST reach: 748 GB."
                ),
            ),
            camera=frame("lpddr5x", "hbm3e", "grace-cpu", "blackwell-gpu", "nvlink-c2c"),
            region_ids=["lpddr5x", "hbm3e", "grace-cpu", "blackwell-gpu", "nvlink-c2c"],
            layer_reveal=_SUPERCHIP,
            trace_cursor=2,
            duration_ms=32_000,
        ),
        TourStep(
            id="pcie-runs-below",
            title="PCIe runs below, not between",
            script=L(
                novice=(
                    "The operating system starts from the four storage drives "
                    "at the bottom, and the other plug-in parts wake: a small "
                    "graphics card for the monitors and a very fast network "
                    "card. They all connect through PCIe, the slot system in "
                    "every PC. In an ordinary AI workstation the AI chip is "
                    "itself a PCIe card, and every piece of a model has to be "
                    "copied through that slot. Here PCIe runs underneath the "
                    "two chips, never between them. The only card in a PCIe "
                    "slot is the small display card."
                ),
                standard=(
                    "The OS boots from the NVMe drives and the PCIe row wakes: "
                    "four SSDs, an RTX PRO 2000 card for the monitors, and a "
                    "ConnectX-8 SuperNIC with two 400 Gb/s ports. In a PCIe "
                    "workstation the AI GPU is one of these cards and every "
                    "model byte crosses the slot. Here PCIe is drawn below "
                    "the superchip, never between its halves, and the only "
                    "GPU in a slot is the display card."
                ),
                expert=(
                    "Boot from NVMe; PCIe row up. PCIe carries peripherals "
                    "only; the compute GPU is not an endpoint on it."
                ),
            ),
            camera=frame("pcie-lanes", "nvme", "display-gpu", "supernic"),
            region_ids=["pcie-lanes", "nvme", "display-gpu", "supernic"],
            layer_reveal=_SUPERCHIP,
            trace_cursor=3,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "A model of about 480 GB is about to be loaded, and on this "
                        "machine no part of it has to be copied from one memory to "
                        "the other. Does that mean loading it will be quick? What "
                        "do you expect?"
                    ),
                    standard=(
                        "A ~480 GB model is about to be mapped with no "
                        "host-to-device copy. Does that make the load a short "
                        "stage?"
                    ),
                    expert=(
                        "~480 GB map, zero explicit copies. Short stage?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Yes. With nothing to copy between the two memories, "
                            "the model is ready almost at once"
                        ),
                        standard=(
                            "Yes: with no copy to make, the load is nearly instant"
                        ),
                        expert=(
                            "Yes, near instant"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "No. The model still has to be read from NVMe once, off "
                            "the drives, and that makes this the longest stage"
                        ),
                        standard=(
                            "No: the model is still read from NVMe once, and that "
                            "makes it the longest stage"
                        ),
                        expert=(
                            "No; read from NVMe once, longest stage"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Partly. Only the share that goes into the fast memory "
                            "is read now, and the rest stays on the drives until it "
                            "is used"
                        ),
                        standard=(
                            "Partly: only the HBM share is read now, and the rest "
                            "stays on disk until used"
                        ),
                        expert=(
                            "Partly; LPDDR5X share read lazily"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The whole model is read from NVMe once, off the drives, "
                        "and laid out across the one shared memory: 220 GB in the "
                        "fast pool and 260 GB in the large one. No copy from one "
                        "memory to the other happens, now or later. But reading it "
                        "off the drives still takes time, and this is the longest "
                        "stage. The shared memory removes the copy that would "
                        "follow the read. It never removes the read."
                    ),
                    standard=(
                        "The model is read from NVMe once and mapped into one "
                        "address space: 220 GB in HBM3e, 260 GB in LPDDR5X, with no "
                        "explicit host-to-device copy now or later. It is still the "
                        "longest stage: coherence removes the copy after the read, "
                        "never the read."
                    ),
                    expert=(
                        "All of it is read from NVMe once and mapped 220/260 GB. "
                        "Longest stage: coherence removes the copy, never the read."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One address space, nothing copied",
            script=L(
                novice=(
                    "This is the moment the machine exists for. An AI model of "
                    "about 480 gigabytes, nearly twice what the fast memory "
                    "can hold, is read from the drives once. The parts used "
                    "for every word go into the fast memory; the parts used "
                    "rarely go into the big one. And then nothing is copied. "
                    "The band across the top is the reason: both memories are "
                    "one space, and the AI chip can read any part of the "
                    "model where it lies. The copied-gigabytes counter reads "
                    "zero, and it will stay there. This is also the slowest "
                    "step, because reading 480 gigabytes off drives takes "
                    "minutes, and no link between chips can change that."
                ),
                standard=(
                    "The signature moment. An illustrative ~480 GB model, "
                    "nearly twice the HBM, is read from NVMe once and mapped "
                    "into one address space: 220 GB in HBM3e, 260 GB in "
                    "LPDDR5X. No explicit host-to-device copy happens, now or "
                    "later, because the GPU can dereference LPDDR5X pages in "
                    "place over NVLink-C2C. The counter for explicit copies "
                    "reads zero. It is also the longest stage, and honestly "
                    "so: coherence removes the copy after the read, never "
                    "the read."
                ),
                expert=(
                    "Map ~480 GB across 748 GB coherent: 220 HBM / 260 "
                    "LPDDR. Model > HBM, resident, 0 GB copied. Disk-bound."
                ),
            ),
            camera=frame("address-space", "lpddr5x", "hbm3e", "nvlink-c2c"),
            region_ids=["address-space", "lpddr5x", "hbm3e", "nvlink-c2c"],
            layer_reveal=_ADDRESS_SPACE,
            trace_cursor=4,
            duration_ms=36_000,
        ),
        TourStep(
            id="the-slow-pool-sets-the-pace",
            title="Placement decides speed, not fit",
            script=L(
                novice=(
                    "The answer streams out one word-piece at a time. For each "
                    "one, the AI chip reads the parts of the model it needs "
                    "from both memories, reaching across the link into the "
                    "big one as if it were its own. Here is the honest catch. "
                    "Only a fifth of each piece's reading comes from the big "
                    "memory, yet it takes about four-fifths of the time, "
                    "because that memory is so much slower. The model runs "
                    "either way. Where each part is placed decides how fast. "
                    "And notice the CPU is dark: its memory is working for "
                    "the AI chip while the CPU itself rests."
                ),
                standard=(
                    "Decode. Each token reads about 12 GB from HBM and 3 GB "
                    "from LPDDR5X (illustrative); the LPDDR5X share crosses "
                    "NVLink-C2C as GPU loads, not copies. Those 3 GB are a "
                    "fifth of the bytes and about four-fifths of the time, "
                    "because HBM is about eighteen times faster. Coherence "
                    "made fit free; placement still sets the token rate. The "
                    "Grace cores are dark while their memory works for the "
                    "GPU."
                ),
                expert=(
                    "Decode ~64 tok/s (illustrative); LPDDR 20% of bytes, "
                    "82% of time. C2C carries loads. Grace cores idle."
                ),
            ),
            camera=frame("lpddr5x", "nvlink-c2c", "blackwell-gpu", "hbm3e"),
            region_ids=["lpddr5x", "nvlink-c2c", "blackwell-gpu", "hbm3e"],
            layer_reveal=_ADDRESS_SPACE,
            trace_cursor=6,
            duration_ms=32_000,
        ),
        TourStep(
            id="an-hour-later",
            title="An hour later, still zero",
            script=L(
                novice=(
                    "An hour of answers later, nothing has changed. The model "
                    "was read from the drives once and has stayed exactly "
                    "where it was put, so the thousandth answer comes as "
                    "quickly as the first. The drives, the network card and "
                    "the CPU are resting; the AI chip and both memories do "
                    "all the work. And the copied-gigabytes counter still "
                    "reads zero, as it has since the power button. That zero "
                    "is the whole idea of this machine."
                ),
                standard=(
                    "An hour on, the token rate is unchanged: placement is "
                    "what the map made it, the NVMe has been read once in "
                    "total, and nothing was paged or evicted. PCIe, the "
                    "drives and the Grace cores are idle; the GPU and both "
                    "memories do the work. Explicit copies: zero on every "
                    "step. A model bigger than the GPU's memory, served from "
                    "one coherent space without a copy step."
                ),
                expert=(
                    "Steady state: same tok/s, placement fixed, 480 GB read "
                    "once, 0 GB copied."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="promax-gb300-tour",
        title="Inside a Pro Max with GB300, as it runs a model",
        intro=L(
            novice=(
                "A guided walk through the workstation as it starts up and "
                "runs a large AI model, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the tour "
                "waits for you."
            ),
            standard=(
                "A narrated walk through the GB300 workstation from power-on "
                "to streaming tokens. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated power-on-to-decode walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: DeskAnatomy) -> TourResponse:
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
