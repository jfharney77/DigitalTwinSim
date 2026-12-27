"""The narrated tour of the Jetson Orin Nano Super Developer Kit — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the map of the kit and its power-mode table, peel
it from the software and the carrier's edge to the board-level parts and
then to the silicon, pin the power-mode trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``same-silicon-new-budget``: generation in the 25 W
row, on the hardware that ran the 15 W row, with hardware changed at zero
and watts over the mode's budget at zero. Every claim the scripts make is
one the engine, the anatomy or ``tests/test_engine.py`` already makes; each
beat's ``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``KitAnatomy`` is unchanged:

    0  software (JetPack, the mode rows, nvpmodel) and the carrier's edge:
       the DC jack, the ports, the header, the camera connectors
    1  board-level parts: the heatsink and fan, storage, power management
    2  the silicon the argument is about: the CPU, the GPU, the memory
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
from .models import KitAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "same-silicon-new-budget"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="orin-nx-module",
        url="/photos/orin-nx-module-1600.webp",
        caption=(
            "A Jetson Orin NX module in its edge socket on another maker's "
            "carrier board, at Computex 2025. It is the Orin Nano's sibling, not "
            "the Orin Nano itself: the same module format and the same Orin "
            "family of chips. Processor, graphics and memory are all on this one "
            "small board, which is why a power mode is a software setting."
        ),
        credit="4300streetcar · CC BY 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "orin-nx-module": ["cpu", "gpu", "memory"],
}

_EDGE = 0
_BOARD = 1
_SILICON = 2

_LAYER_OF_KIND = {
    "cooling": _BOARD, "storage": _BOARD, "regulator": _BOARD,
    "cpu": _SILICON, "gpu": _SILICON, "memory": _SILICON,
}


def layer_map(anatomy: KitAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _EDGE) for r in anatomy.regions}


def build_tour(anatomy: KitAnatomy) -> Tour:
    """The Jetson Orin Nano Super tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-kit-and-a-table",
            title="A kit, and a table of power modes",
            script=L(
                novice=(
                    "This is a map of a small computer for running "
                    "artificial-intelligence models, NVIDIA's Jetson Orin "
                    "Nano Super Developer Kit. The map has two halves. "
                    "On the right is the hardware, the things you could "
                    "pick up: a board with sockets, and on it a smaller "
                    "board holding the processor, the graphics processor "
                    "and the memory. On the left is software, and the "
                    "three matching boxes in the middle of it are the "
                    "rows of a table. Each row is a power mode: an "
                    "allowance of electricity and a set of speed limits. "
                    "Nothing is switched on yet. Watch one number through "
                    "this tour: hardware changed. It counts parts added "
                    "or removed since the start. This kit got faster in "
                    "2024, and that number is how we check what the "
                    "upgrade actually was."
                ),
                standard=(
                    "A Jetson Orin Nano Super Developer Kit, drawn in two "
                    "halves. On the right is hardware: the reference "
                    "carrier board and, on it, the Orin Nano 8GB module. "
                    "On the left is software: JetPack, the power-mode "
                    "table as three identical rows, and nvpmodel, the "
                    "tool that applies a row. The kit is unpowered. The "
                    "engine has read the right half into a parts list of "
                    "eleven entries, and the counter to watch is hardware "
                    "changed: how far any later parts list differs from "
                    "that one."
                ),
                expert=(
                    "Hardware right (BOM of 11), software left (JetPack, "
                    "three nvpmodel rows). Unpowered. Watch "
                    "hardwareChanged."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_EDGE,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="boots-into-a-row",
            title="The kit boots into a row",
            script=L(
                novice=(
                    "The power goes in and the kit starts up from its "
                    "storage card. One of the first things the system "
                    "does is run the small tool at the bottom left, "
                    "nvpmodel. It looks up which row of the table was "
                    "chosen last time and applies it. Today that is the "
                    "top row, the 15-watt mode. Applying a row means "
                    "setting limits: how many processor cores may run, "
                    "and how fast the processor, the graphics processor "
                    "and the memory are allowed to go. Those limits are "
                    "what keep the main chip inside its 15-watt "
                    "allowance. Nothing in the hardware enforces 15. The "
                    "chip would happily use more. The software simply "
                    "does not let it run fast enough to."
                ),
                standard=(
                    "Power on. JetPack boots from the microSD card and "
                    "the nvpmodel service applies the stored row: id 0, "
                    "the 15 W mode, with the CPU capped at 1,497.6 MHz, "
                    "the GPU at 612 MHz and the memory controller at "
                    "2,133 MHz. The budget is kept by those caps. The "
                    "regulators would deliver more; the software limits "
                    "what the silicon can ask for. The module draws about "
                    "8 W during boot, an illustrative figure against a "
                    "sourced 15 W budget."
                ),
                expert=(
                    "Boot from microSD; nvpmodel applies id 0: 15 W, "
                    "1,497.6 / 612 / 2,133 MHz. Budget kept by caps."
                ),
            ),
            camera=frame("jetpack", "mode-15w", "mode-25w", "mode-maxn", "nvpmodel", "sd-card", "cooling"),
            region_ids=["jetpack", "nvpmodel", "mode-15w", "sd-card"],
            layer_reveal=_BOARD,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="eight-gigabytes-shared",
            title="One pool of memory, 8 GB",
            script=L(
                novice=(
                    "Now a language model is loaded from the solid-state "
                    "drive. Look at the wide block under the processor "
                    "and the graphics processor. That is the memory, and "
                    "it is drawn across both of them because both of them "
                    "use it. There are 8 gigabytes and that is all there "
                    "is: the system, the model, and the model's working "
                    "space share it. This model has about three billion "
                    "numbers in it, squeezed down so that they take about "
                    "2 gigabytes. With everything else, about 4.2 of the "
                    "8 are in use, by our estimate. Here is the second "
                    "thing this kit teaches. Speed is something a power "
                    "mode can change. Room is not. A model that needs 9 "
                    "gigabytes cannot run here in any mode."
                ),
                standard=(
                    "The model is loaded from NVMe: Llama 3.2 3B at four "
                    "bits per weight. The memory region spans the CPU and "
                    "the GPU because it is one pool that both address, so "
                    "the weights are resident once and nothing is copied "
                    "to a separate graphics memory. The ledger reads 4.2 "
                    "of 8 GB: 1.6 for the system, 2.0 of weights, 0.6 of "
                    "runtime state, illustrative uses against a sourced "
                    "total. No row of the mode table changes that total. "
                    "Capacity decides which models fit; the mode decides "
                    "how fast a model that fits will run."
                ),
                expert=(
                    "Llama 3.2 3B INT4 from NVMe into unified LPDDR5: 4.2 "
                    "of 8 GB (illustr.). Capacity is mode-invariant."
                ),
            ),
            camera=frame("cpu", "gpu", "memory", "pmic", "sd-card", "m2-nvme"),
            region_ids=["memory", "cpu", "m2-nvme"],
            layer_reveal=_SILICON,
            trace_cursor=2,
            duration_ms=28_000,
            photo_id="orin-nx-module",
        ),
        TourStep(
            id="fifteen-watts-spent",
            title="Generation at 15 W",
            script=L(
                novice=(
                    "The model starts writing. Each small piece of a word "
                    "it produces is called a token, and to make one the "
                    "graphics processor reads through the whole model in "
                    "memory. So two limits matter most: how fast the "
                    "graphics processor runs and how fast memory can be "
                    "read. In the 15-watt mode the kit writes 27.7 tokens "
                    "a second. NVIDIA measured that figure for this model "
                    "on the kit as it was before the Super update. The "
                    "main chip is using about 14.5 of its 15 watts, by "
                    "our estimate. The allowance is nearly all spent, and "
                    "the counter for watts over the budget reads zero."
                ),
                standard=(
                    "Generation in the 15 W row: 27.7 tokens per second, "
                    "NVIDIA's benchmark figure for Llama 3.2 3B on the "
                    "original configuration, whose 15 W row is within 2% "
                    "of this one. Each token is a pass over the weights, "
                    "so the rate follows the GPU clock and the memory "
                    "bandwidth, the two things the row caps. The module "
                    "ledger sums to 14.5 W against 15, illustrative watts "
                    "and a computed sum, and watts over the mode's budget "
                    "is zero. The row's budget is spent."
                ),
                expert=(
                    "15 W row: 27.7 tok/s (NVIDIA), 14.5 of 15 W "
                    "(illustr.), over budget 0."
                ),
            ),
            camera=frame("cooling", "cpu", "gpu", "memory", "pmic"),
            region_ids=["gpu", "memory", "cpu", "cooling"],
            layer_reveal=_SILICON,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-command-no-screwdriver",
            title="One command, no screwdriver",
            script=L(
                novice=(
                    "Here is the upgrade. One line is typed: sudo "
                    "nvpmodel -m 1. The tool picks the second row of the "
                    "table, the 25-watt mode, and applies it. The kit "
                    "does not restart, and the model stays where it is in "
                    "memory. Read what the new row says. The graphics "
                    "processor may run half as fast again. Memory may be "
                    "read half as fast again. The allowance rises from 15 "
                    "watts to 25. And the processor's top speed is "
                    "lowered a little, because the row hands more of the "
                    "allowance to the parts a model leans on. Four "
                    "settings changed. This second row is the thing "
                    "NVIDIA shipped in the Super update. The older table "
                    "ended at 15 watts."
                ),
                standard=(
                    "One command: sudo nvpmodel -m 1. Row 1 of the Super "
                    "table is applied live; NVIDIA's file gives both rows "
                    "the same GPU power-gating mask, and the reboot NVIDIA "
                    "documents is for a mask that differs. The budget goes "
                    "from 15 to 25 W, "
                    "the GPU cap from 612 to 918 MHz, and the memory "
                    "controller from 2,133 to 3,199 MHz, which NVIDIA "
                    "quotes as 68 to 102 GB/s. The CPU cap falls from "
                    "1,497.6 to 1,344 MHz. A row divides a budget, and "
                    "this one favours the GPU and the memory. Settings "
                    "changed reads four. This row is the update: the "
                    "table for this module used to hold 15 W and 7 W."
                ),
                expert=(
                    "nvpmodel -m 1, live. 25 W: GPU 918 MHz, EMC "
                    "3,199 MHz, CPU 1,344 MHz. settingsChanged 4."
                ),
            ),
            camera=frame("jetpack", "mode-15w", "mode-25w", "mode-maxn", "nvpmodel"),
            region_ids=["nvpmodel", "mode-25w"],
            layer_reveal=_SILICON,
            trace_cursor=4,
            duration_ms=28_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "One command has just changed the power mode from 15 watts "
                        "to 25 watts, and no part was touched. The language model "
                        "produced 27.7 tokens, or pieces of words, each second at "
                        "15 watts. The same request is about to run again. What "
                        "speed do you expect?"
                    ),
                    standard=(
                        "The 25 W row is applied and nothing was swapped. The model "
                        "ran at 27.7 tokens per second in the 15 W row. What rate "
                        "does the same prompt reach now?"
                    ),
                    expert=(
                        "15 W row gave 27.7 tokens/s. Same prompt, 25 W row: rate?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The same 27.7 tokens each second, because none of the "
                            "hardware was changed"
                        ),
                        standard=(
                            "Still 27.7 tokens per second, because the hardware is the "
                            "same"
                        ),
                        expert=(
                            "Unchanged; same silicon"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "About 39 tokens each second, which is 1.4 times as fast"
                        ),
                        standard=(
                            "About 39 tokens per second, 1.4 times the 15 W rate"
                        ),
                        expert=(
                            "About 39; 1.4 times"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "About 47 tokens each second, which is the full 1.7 times "
                            "NVIDIA advertises"
                        ),
                        standard=(
                            "About 47 tokens per second, the full 1.7 times NVIDIA "
                            "claims"
                        ),
                        expert=(
                            "About 47; 1.7 times"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The hardware in use is exactly the same as at 15 watts, "
                        "and only the row of limits has changed. The speed is about "
                        "39 tokens each second, 1.4 times the 15 watt speed. That "
                        "figure is worked out between NVIDIA's two published "
                        "numbers, 27.7 and 43.1, and is not a measurement. NVIDIA's "
                        "own claim of up to 1.7 times is for the top of the table. "
                        "The counter of hardware changes reads zero, and the memory "
                        "is still 8 GB."
                    ),
                    standard=(
                        "The rate rises, though by less than NVIDIA's headline figure. "
                        "The hardware lit is identical to the 15 W step, and only "
                        "the row has changed. The rate is about 39 tokens per "
                        "second, 1.4 times the 15 W rate; that is an interpolation "
                        "between NVIDIA's 27.7 and 43.1, not a measurement, and "
                        "NVIDIA's own claim is up to 1.7 times at the top of the "
                        "table. Hardware changed is zero. The memory is still 8 GB."
                    ),
                    expert=(
                        "Same lit hardware, new row: about 39 tokens/s, 1.4 times, "
                        "interpolated between NVIDIA's 27.7 and 43.1. The 1.7 times "
                        "is top-of-table. Hardware changed: zero."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The same silicon, a new budget",
            script=L(
                novice=(
                    "The same question is asked, and the same model "
                    "answers. Look at the right half of the map. The "
                    "blocks that are lit are exactly the blocks that were "
                    "lit at 15 watts: the same processor, the same "
                    "graphics processor, the same memory, the same "
                    "heatsink. On the left, a different row is lit. That "
                    "is the only difference, and the kit now writes about "
                    "39 tokens a second where it wrote 27.7. Hardware "
                    "changed reads zero. It is worked out by comparing "
                    "the parts list now with the parts list at the start, "
                    "and if even the memory chip had been swapped it "
                    "would read two. Watts over the budget reads zero as "
                    "well: the chip uses about 24 watts against an "
                    "allowance of 25. A note on the 39. NVIDIA published "
                    "27.7 for the old kit and 43.1 for the fastest Super "
                    "mode. Nobody published the 25-watt figure, so ours "
                    "sits on a straight line between them. The chip "
                    "could always do this. The old table never asked."
                ),
                standard=(
                    "The same prompt in the 25 W row. The hardware lit is "
                    "identical to the 15 W step, the weights are the ones "
                    "already resident, and only the row has changed. The "
                    "rate is about 39 tokens per second, 1.4 times the "
                    "15 W rate; that is an interpolation between NVIDIA's "
                    "27.7 and 43.1, not a measurement, and NVIDIA's own "
                    "claim is up to 1.7 times at the top of the table. "
                    "Hardware changed is zero, computed by comparing "
                    "parts lists, and it would read two if a single part "
                    "were swapped. Watts over the mode's budget is zero: "
                    "24 W of 25, illustrative watts. The same loads "
                    "against the 15 W row read 9 W over, which is why "
                    "the speed needed a new row and nothing else. The "
                    "memory is still 8 GB."
                ),
                expert=(
                    "25 W row, same BOM: about 39 tok/s (interpolated), "
                    "24 of 25 W, hardwareChanged 0, wattsOverModeBudget 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["mode-25w", "cpu", "gpu", "memory", "cooling"],
            layer_reveal=_SILICON,
            trace_cursor=5,
            duration_ms=38_000,
        ),
        TourStep(
            id="heat-is-the-price",
            title="Ten minutes later",
            script=L(
                novice=(
                    "Ten minutes on, the model is still writing at the "
                    "same speed, and this is where the faster mode is "
                    "paid for. Every watt the chip uses becomes heat, and "
                    "the heat leaves through the same heatsink and fan "
                    "the kit always had. With 24 watts going in where "
                    "there were 14.5, the chip settles at about 70 "
                    "degrees where it sat near 52, and the fan works "
                    "harder. The system only starts slowing itself down "
                    "at 99 degrees, so the speed holds. Those "
                    "temperatures are our estimates; the 99 is NVIDIA's. "
                    "The other cost is thrift. At 15 watts a joule of "
                    "energy bought about 1.9 tokens. At 25 it buys about "
                    "1.6. On a battery, that is the number that matters."
                ),
                standard=(
                    "Ten minutes into the 25 W run, at thermal steady "
                    "state. The heatsink and fan are the ones that "
                    "handled 14.5 W; at 24 W the junction settles near "
                    "70 C where it settled near 52 C, illustrative "
                    "temperatures compared with NVIDIA's 99 C "
                    "software-throttling trip point. The margin holds, so "
                    "the rate holds. With the fan stopped the same model "
                    "passes 99 C and throttles, which is the caution "
                    "NVIDIA attaches to the new modes. The second cost is "
                    "energy: about 1.6 tokens per joule against 1.9. This "
                    "is the trace's longest stage, because sustained heat "
                    "is what the larger budget costs."
                ),
                expert=(
                    "Steady at 24 W: Tj about 70 C (illustr.) against a "
                    "99 C trip, no throttle; 1.63 against 1.91 tok/J."
                ),
            ),
            camera=frame("cooling", "cpu", "gpu", "memory", "pmic"),
            region_ids=["cooling", "gpu", "cpu", "memory"],
            layer_reveal=_SILICON,
            trace_cursor=6,
            duration_ms=32_000,
        ),
        TourStep(
            id="settings-go-back",
            title="A setting goes back",
            script=L(
                novice=(
                    "One more line is typed, sudo nvpmodel -m 0, and the "
                    "15-watt row is back. The model keeps writing, at "
                    "27.7 tokens a second again, and the chip starts to "
                    "cool. Look at the whole map one last time. Across "
                    "the session four settings changed and then changed "
                    "back. Hardware changed stayed at zero the entire "
                    "time, and the chip never went over whichever "
                    "allowance was in force. That is what the Super kit "
                    "is: a more generous table for a chip people already "
                    "owned. The power mode is a budget, and software "
                    "chooses it. The one limit software cannot choose is "
                    "the 8 gigabytes of memory."
                ),
                standard=(
                    "sudo nvpmodel -m 0 restores the 15 W row: 27.7 "
                    "tokens per second on 14.5 W, with the junction "
                    "cooling back toward 52 C. Settings changed returns "
                    "to zero. Hardware changed and watts over the mode's "
                    "budget read zero on every step, each computed from "
                    "a ledger. The Super kit is a new power-mode table "
                    "for existing silicon, a budget that software chooses "
                    "and can choose again; the costs are heat and tokens "
                    "per joule, and the limit no row touches is the 8 GB "
                    "of unified memory. The Dell Pro 5 Micro twin in "
                    "this repo keeps the same ledger against a budget "
                    "that a power adapter fixes."
                ),
                expert=(
                    "nvpmodel -m 0: back to 27.7 tok/s, 14.5 W. BOM delta "
                    "0 and over budget 0 throughout; 8 GB fixed."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["nvpmodel", "mode-15w"],
            layer_reveal=_EDGE,
            trace_cursor=7,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="jetson-orin-nano-super-tour",
        title="The same silicon, a different power mode",
        intro=L(
            novice=(
                "A guided walk through one session on a small AI "
                "computer, narrated beat by beat: one model, two power "
                "modes, and a parts list that never changes. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one session on a Jetson Orin "
                "Nano Super Developer Kit across two power modes. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated power-mode trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: KitAnatomy) -> TourResponse:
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
