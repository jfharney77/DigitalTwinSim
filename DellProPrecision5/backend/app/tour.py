"""The narrated tour of the Dell Pro Precision 5 16 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats that
move a camera over the laptop's underside, lift the base cover, go down to
the processor and the memory module beside it, pin the upgrade trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``module-out-board-stays``: the 16 GB module lifts off
and the ledger reads one part, zero mainboards. Every claim the scripts make
is one the engine, the anatomy or the tests already make; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what you see from outside: the base cover
    1  under the cover: battery, cooling, drive, charging, graphics
    2  the subject: the processor, the connector and the memory module
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourPhoto,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import LaptopAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "module-out-board-stays"

_OUTSIDE = 0
_UNDER_COVER = 1
_MEMORY_PATH = 2


def layer_map(anatomy: LaptopAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "cover":
            layers[region.id] = _OUTSIDE
        elif region.kind in {"cpu", "connector", "memory"}:
            layers[region.id] = _MEMORY_PATH
        else:
            layers[region.id] = _UNDER_COVER
    return layers


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "lpcamm2-module": ("lpcamm2",),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="lpcamm2-module",
            url="/photos/lpcamm2-module-1600.webp",
            caption="A generic LPCAMM2 memory module (an Essencore part on a trade-show stand, not Dell's). The LPDDR5X chips sit on a small board that is screwed down onto a pad of contacts, so it can be removed.",
            credit="4300streetcar · CC BY 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: LaptopAnatomy) -> Tour:
    """The Pro Precision 5 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    soldered = [r.id for r in anatomy.regions if r.attach == "soldered"]

    steps = [
        TourStep(
            id="a-laptop-from-below",
            title="A workstation laptop, cover off",
            script=L(
                novice=(
                    "This is the Dell Pro Precision 5 16, a laptop built for "
                    "engineering and design work. We are looking at a map of "
                    "it from underneath with the bottom cover removed, not a "
                    "photograph. Fans and cooling pipes run across the top. "
                    "In the middle row are the chips: graphics on the left, "
                    "the processor in the centre, and right beside the "
                    "processor a card of memory. The battery fills the row "
                    "below. This tour is about that memory card, and about "
                    "one unusual fact: it comes out. The laptop is running, "
                    "and it does not have enough memory for its job."
                ),
                standard=(
                    "The Dell Pro Precision 5 16, drawn from below with the "
                    "base cover off: cooling across the top, the mainboard "
                    "row with the graphics chip, the Panther Lake processor "
                    "and, against the processor, an LPCAMM2 memory module; "
                    "the SSD and charging circuit to the right; the battery "
                    "beneath. The tour follows one job, a memory upgrade "
                    "from 16 GB to 64 GB, and one counter: mainboards "
                    "replaced. The machine is running on 16 GB and is "
                    "short of it."
                ),
                expert=(
                    "Pro Precision 5 16, underside: cooling, dGPU, PTL-H SoC, "
                    "LPCAMM2 beside it, SSD, pack. Running on 16 GB."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-drive-doing-memorys-job",
            title="Sixteen gigabytes for a forty-gigabyte job",
            script=L(
                novice=(
                    "The work on this laptop needs about 40 gigabytes of "
                    "memory, and the laptop has 16. Memory is the fast "
                    "workspace beside the processor. When it is full, the "
                    "laptop parks the overflow on its storage drive, the "
                    "small card on the right, and fetches pieces back as "
                    "they are needed. That keeps things running, but the "
                    "drive is far slower than memory, so the work stutters. "
                    "The memory itself is not slow. There is simply too "
                    "little of it. These numbers are examples, not "
                    "measurements."
                ),
                standard=(
                    "The working set is about 40 GB (illustrative) against a "
                    "16 GB module, so 24 GB is paged to the SSD, and the "
                    "drive is lit because it is standing in for memory. The "
                    "memory that is there is fast: LPDDR5X at 8533 MT/s, "
                    "both channels on the one module. On a laptop with "
                    "soldered memory this is where the story stops, because "
                    "the capacity bought is the capacity kept."
                ),
                expert=(
                    "40 GB working set on 16 GB @ 8533: 24 GB paged, SSD "
                    "busy. Capacity-bound, not speed-bound."
                ),
            ),
            camera=frame("soc", "lpcamm2", "ssd", pad=3.0),
            region_ids=["soc", "connector", "lpcamm2", "ssd"],
            layer_reveal=_UNDER_COVER,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="why-it-sits-beside-the-processor",
            photo_id="lpcamm2-module",
            title="Why this memory was always soldered",
            script=L(
                novice=(
                    "The laptop is now shut down and its cover is off. Look "
                    "at how close the memory card sits to the processor: "
                    "they are almost touching. That closeness is the whole "
                    "trick. This kind of memory saves power by using very "
                    "faint electrical signals, and faint signals only "
                    "arrive intact over a very short path. For years the "
                    "only way to get a path that short was to solder the "
                    "memory permanently onto the main board, next to the "
                    "processor. Here the memory is on its own small card, "
                    "pressed flat against the board at the same spot."
                ),
                standard=(
                    "With the cover off, the geometry is the lesson. The "
                    "module sits against the processor with only a thin "
                    "connector between. LPDDR5X runs at low voltage, and "
                    "the further a signal travels the more voltage it needs "
                    "to arrive cleanly, so this memory was soldered to the "
                    "mainboard beside the processor; the XPS 14 twin is "
                    "that design. LPCAMM2, a JEDEC standard that grew from "
                    "Dell's CAMM, keeps the short path and moves the chips "
                    "onto a board that can be unscrewed."
                ),
                expert=(
                    "Cover off. Module abuts the SoC; only the compression "
                    "connector between. Short path is why LPDDR5X was "
                    "soldered; LPCAMM2 keeps the path on a removable board."
                ),
            ),
            camera=frame("soc", "connector", "lpcamm2", pad=3.0),
            region_ids=["soc", "connector", "lpcamm2"],
            layer_reveal=_MEMORY_PATH,
            trace_cursor=2,
            question=TourQuestion(
                prompt=L(
                    novice="The upgrade is about to begin. The laptop has a 16 GB memory module and is getting a 64 GB one. Before the new module goes in, what do you think has to come out of the laptop and leave it?",
                    standard="The swap from 16 GB to 64 GB is about to start. What has to leave the machine for the memory to change?",
                    expert="16 GB to 64 GB. What leaves the machine?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="The whole main board, along with the processor and graphics chip attached to it, because fast laptop memory is part of the board",
                        standard="The mainboard, with the processor and graphics chip soldered to it",
                        expert="The mainboard and everything soldered to it",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="The old memory module and nothing else. One small part is unscrewed and lifted off, and the main board stays where it is",
                        standard="The old 16 GB module and nothing else: one module, no mainboard",
                        expert="The 16 GB LPCAMM2: one module, zero mainboards",
                    )),
                    TourChoice(text=L(
                        novice="Nothing at all. The new module is fitted in a spare place next to the old one, and the laptop keeps both",
                        standard="Nothing: the 64 GB module is added beside the 16 GB one",
                        expert="Nothing; the new module is additive",
                    )),
                ],
                explanation=L(
                    novice="The twin asks what has to leave the laptop for the memory to change, and works out the answer from how each part is attached. The answer is one module and no main boards. Everything soldered to the board stays: the processor, the graphics chip and its memory, and the charging circuit. If the memory were soldered down, the same question would give one main board and six parts. The honest half is that the answer is one and not zero. The laptop has a single slot, so the old module has to go, though it comes out undamaged and can be used again.",
                    standard="The ledger asks what must leave the machine for the memory to change and computes it from how each part is attached: one module, zero mainboards. Solder the memory down and the same question returns one mainboard and six parts. The count is one and not zero because there is a single slot, so the old module is displaced, though intact and reusable.",
                    expert="Ledger: one module, zero mainboards; soldered, the same question returns one mainboard and six parts. One, not zero: a single slot displaces the old module, intact and reusable.",
                ),
            ),
            duration_ms=30_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            photo_id="lpcamm2-module",
            title="The module comes out, the board stays",
            script=L(
                novice=(
                    "A few screws are undone and the old memory card lifts "
                    "away. Everything lit in the picture is staying exactly "
                    "where it is: the processor, the graphics chip and its "
                    "own memory, the charging circuit. They are all "
                    "soldered to the main board, and the main board is not "
                    "going anywhere. One part has left the laptop, and it "
                    "still works. Now imagine the same laptop with its "
                    "memory soldered down. To change the memory you would "
                    "have to change the whole board, and every one of "
                    "those lit parts would leave with it: six parts "
                    "instead of one. The counter for main boards replaced "
                    "reads zero, and it stays at zero to the end."
                ),
                standard=(
                    "The screws come out and the 16 GB module lifts off its "
                    "connector. Lit, besides the empty slot, is everything "
                    "soldered to the mainboard: processor, graphics chip, "
                    "GDDR7, charging circuit, the connector pads. All of it "
                    "stays. The twin's ledger asks what must leave the "
                    "machine for the memory to change, and computes the "
                    "answer from how each part is attached: one module, "
                    "zero mainboards. Solder the memory down and the same "
                    "question returns one mainboard and six parts. The "
                    "honest half is that the count is one and not zero: "
                    "there is a single slot, so the old module is "
                    "displaced, though intact and reusable."
                ),
                expert=(
                    "Module off. Ledger from attach fields: 1 part, 0 "
                    "boards. Soldered counterfactual: 6 parts, 1 board. "
                    "Single slot, so the old module leaves."
                ),
            ),
            camera=frame(*soldered, "lpcamm2", pad=2.5),
            region_ids=["lpcamm2", *soldered],
            layer_reveal=_MEMORY_PATH,
            trace_cursor=3,
            duration_ms=42_000,
        ),
        TourStep(
            id="pressed-not-plugged",
            title="Pressed on, not plugged in",
            script=L(
                novice=(
                    "The new 64 gigabyte card goes onto the same spot and "
                    "its screws are tightened. Notice there is no socket to "
                    "push it into. Under the card are hundreds of tiny "
                    "contact points, and they simply press against matching "
                    "points on the board. The screws supply the pressure. "
                    "A socket would add length to every connection, and "
                    "that extra length is exactly what this kind of memory "
                    "cannot tolerate. The price of the trick is small but "
                    "real: the very fastest soldered memory still runs a "
                    "little faster than this card does."
                ),
                standard=(
                    "The 64 GB module is seated and screwed down. There is "
                    "no edge socket: a compression connector sits between "
                    "pads under the module and pads on the board, and the "
                    "screws load it. That avoids the stub an SO-DIMM socket "
                    "adds, which is why SO-DIMMs carry ordinary DDR5 and "
                    "not LPDDR5X. The cost shows in one number. This "
                    "module runs at 8533 MT/s; the XPS 14 twin's soldered "
                    "64 GB runs at 9600. Installed memory is 64 GB and "
                    "none of it is usable yet."
                ),
                expert=(
                    "64 GB seated on the compression connector; no socket "
                    "stub. 8533 MT/s vs 9600 soldered. Installed 64, "
                    "usable 0."
                ),
            ),
            camera=frame("connector", "lpcamm2", pad=4.0),
            region_ids=["connector", "lpcamm2"],
            layer_reveal=_MEMORY_PATH,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-long-first-boot",
            title="The long first boot",
            script=L(
                novice=(
                    "The cover is back on and the power button is pressed. "
                    "Then, for a few minutes, the screen stays dark. This "
                    "is the slowest part of the job, and nothing is wrong. "
                    "Memory this fast needs the processor to time its "
                    "signals to every wire very exactly, and the right "
                    "timings are different for each card. The laptop knew "
                    "the old card. It has never met this one, so it "
                    "measures everything again from the beginning. The "
                    "thing to do is wait. The time shown here is an "
                    "example; Dell does not publish one."
                ),
                standard=(
                    "First power-on. Firmware sees a module that does not "
                    "match its saved training data and runs full memory "
                    "training: per-lane timing and voltage calibration at "
                    "8533 MT/s across 64 GB, for minutes, with the display "
                    "dark (three here, illustrative; Dell publishes no "
                    "figure). It is the longest stage of the trace, as "
                    "DDR5 training is in the R760 twin, and it is the "
                    "honest cost of memory that can change: the machine "
                    "must be ready to measure it again."
                ),
                expert=(
                    "Identity mismatch, full retrain, 64 GB @ 8533, minutes, "
                    "display dark. Max dwell; time illustrative."
                ),
            ),
            camera=frame("soc", "connector", "lpcamm2", pad=3.0),
            region_ids=["soc", "connector", "lpcamm2"],
            layer_reveal=_MEMORY_PATH,
            trace_cursor=6,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-same-work-with-room",
            title="The same work, with room",
            script=L(
                novice=(
                    "The laptop is closed up and back at work. The same job "
                    "that needed 40 gigabytes now fits in memory with room "
                    "to spare, so nothing is parked on the drive and the "
                    "stutter is gone. The memory is exactly as fast as it "
                    "was; there is four times as much. One part was "
                    "replaced, the old card, which can be used in another "
                    "machine. No main board was replaced. The limits are "
                    "worth remembering too: there is one slot, 64 gigabytes "
                    "is the largest card Dell lists, and the graphics "
                    "chip's own memory is still soldered."
                ),
                standard=(
                    "Back at work with 64 GB usable at the same 8533 MT/s. "
                    "The 40 GB working set is resident, paged-to-disk reads "
                    "zero, and the SSD is quiet. Final ledger: one module "
                    "retired and reusable, zero mainboards, against one "
                    "mainboard and six parts for the soldered design. What "
                    "the module did not buy: a second slot, more than "
                    "64 GB, the top soldered speed, or replaceable graphics "
                    "memory."
                ),
                expert=(
                    "64 GB @ 8533, 0 paged. 1 module / 0 boards; cf 6 parts "
                    "/ 1 board. One slot, 64 GB cap, GDDR7 soldered."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="pro-precision-5-tour",
        title="Inside a Pro Precision 5, as its memory is upgraded",
        intro=L(
            novice=(
                "A guided walk through the laptop as its memory card is "
                "swapped for a larger one, narrated beat by beat. Sit back "
                "and watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through a memory upgrade on the Pro "
                "Precision 5 16, from short of memory to 64 GB. Watch it "
                "play, or pause and explore; Resume tour brings the camera "
                "back."
            ),
            expert="Narrated LPCAMM2 swap walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LaptopAnatomy) -> TourResponse:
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
