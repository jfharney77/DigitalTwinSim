"""The narrated tour of the Dell Pro 5 Micro — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the map of the box and its power path, peel it
from what sits outside and on the chassis edge to the board-level parts and
then to the processor, memory and drives, pin the workday trace at the
moments that carry the story, and narrate each one. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``the-brick-is-the-budget``: the day's peak, with the
USB ports loaded, 85 W drawn against a 90 W adapter and zero over. Every
claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``DeskAnatomy`` is unchanged:

    0  outside the box and on its edge: the outlet, the adapter, the USB
       devices, and every connector
    1  board-level parts: voltage regulators, the embedded controller, the
       heatsink and blower, the Wi-Fi card
    2  the laptop parts the argument is about: the processor, the SO-DIMMs,
       the M.2 drives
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
from .models import DeskAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-brick-is-the-budget"

_EDGE = 0
_BOARD = 1
_PARTS = 2

_LAYER_OF_KIND = {
    "regulator": _BOARD, "management": _BOARD, "cooling": _BOARD, "wireless": _BOARD,
    "soc": _PARTS, "memory": _PARTS, "storage": _PARTS,
}


def layer_map(anatomy: DeskAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _EDGE) for r in anatomy.regions}


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "optiplex-3060-micro": ("soc", "sodimm-a", "sodimm-b", "m2-a", "cooling", "usb-ports"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="optiplex-3060-micro",
            url="/photos/optiplex-3060-micro-1600.webp",
            caption="A Dell OptiPlex 3060 Micro, an earlier generation of Dell's one-litre desktop, not the Pro 5 Micro this twin models. There is no power supply in a case this size; it sits outside, as a brick.",
            credit="Cjp24 · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: DeskAnatomy) -> Tour:
    """The Pro 5 Micro tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-litre-of-laptop-parts",
            title="A desktop the size of a paperback",
            script=L(
                novice=(
                    "This is a map of a small desktop computer, the Dell "
                    "Pro 5 Micro, and of where its electricity comes from. "
                    "The dashed outline on the right is the computer's "
                    "case, which holds a little over one litre. On the "
                    "left are three things outside the case: a wall "
                    "socket, a power brick, and the gadgets you might "
                    "plug into its USB ports. Nothing is plugged in yet. "
                    "The machine is this small because it is built from "
                    "laptop parts, and because its power supply is the "
                    "brick, not something inside the case. Watch one "
                    "number through this tour: watts over budget. The "
                    "brick can give 90 watts. The number says how far "
                    "past that the machine has gone, and it should stay "
                    "at zero."
                ),
                standard=(
                    "A Dell Pro 5 Micro and its power path. The outline "
                    "on the right is the 1.17-litre chassis; on the left, "
                    "outside it, are the wall outlet, the external 90 W "
                    "adapter and the devices the USB ports feed. Nothing "
                    "is connected yet. The machine is a desktop built "
                    "from laptop parts, and the part it leaves out of the "
                    "box entirely is the power supply. The counter to "
                    "watch is over-budget watts: the draw above the "
                    "adapter's rating, computed on every step."
                ),
                expert=(
                    "1.17 L chassis right; mains, 90 W brick, USB loads "
                    "left. Unplugged. Watch overBudgetWatts."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_EDGE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="power-arrives-converted",
            title="The power supply is on the floor",
            script=L(
                novice=(
                    "The brick is plugged in. Its job is to turn the "
                    "wall's high-voltage electricity into the gentle 19.5 "
                    "volts the computer runs on. In an ordinary desktop a "
                    "metal box inside the case does this. Here it happens "
                    "on the floor, and the electricity arrives at the "
                    "small socket on the edge of the case already "
                    "converted. Two things follow. The case can be tiny, "
                    "and the heat the conversion wastes never gets inside "
                    "it. Even with the computer switched off, a small "
                    "controller chip is awake, watching the power button "
                    "and listening on the network so that IT staff can "
                    "reach the machine from far away. It uses about a "
                    "watt, which is our estimate."
                ),
                standard=(
                    "The adapter is connected. It is the machine's only "
                    "AC-to-DC stage, and it sits outside the chassis: "
                    "19.5 V arrives at the DC-in jack already converted, "
                    "and the conversion loss is shed on the floor. Count "
                    "the adapter-kind blocks inside the chassis outline "
                    "and there are none, which is how the counter "
                    "internal power supplies gets its zero. On standby "
                    "power the embedded controller and Intel vPro's "
                    "remote management are already awake, at about 1.2 W "
                    "(illustrative)."
                ),
                expert=(
                    "Only AC-DC stage is external; internalPowerSupplies "
                    "= 0 by count. S5: EC + AMT on standby rail, 1.2 W "
                    "(illustr.)."
                ),
            ),
            camera=frame("mains", "adapter", "dc-in", "regulators", "management"),
            region_ids=["adapter", "dc-in", "management"],
            layer_reveal=_BOARD,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="laptop-parts-inside",
            photo_id="optiplex-3060-micro",
            title="What is in the box",
            script=L(
                novice=(
                    "The power button is pressed and the machine starts. "
                    "Look at what is doing the work. The processor is a "
                    "laptop processor, fixed permanently to the main "
                    "board. The memory is on two short sticks called "
                    "SO-DIMMs, the kind laptops use, and they can be "
                    "pulled out and replaced. The drives are two "
                    "gum-stick-sized cards called M.2 drives. There is no "
                    "slot for a graphics card and no room for one. "
                    "Starting up takes about 45 watts for a few seconds, "
                    "half of what the brick can give. Each part's share "
                    "is added up, and the total is checked against 90."
                ),
                standard=(
                    "Boot. The parts now lit are the laptop parts: a "
                    "Core Ultra 7 366H soldered to the board, two "
                    "socketed DDR5 SO-DIMMs, and an M.2 SSD. There is no "
                    "card slot; the one expansion point is an option-port "
                    "bay on the rear. The ledger for this step is "
                    "package 30, memory 3, storage 4, platform 6 and "
                    "ports 2, a total of 45 W against a 90 W rating. "
                    "Those watts are illustrative; the sum and the "
                    "comparison are exact."
                ),
                expert=(
                    "Boot: soldered 366H, 2 x SO-DIMM, M.2. Ledger 45 W "
                    "of 90 (illustr.). No card slot."
                ),
            ),
            camera=frame("regulators", "soc", "cooling", "sodimm-a", "sodimm-b", "m2-a", "m2-b"),
            region_ids=["soc", "sodimm-a", "sodimm-b", "m2-a"],
            layer_reveal=_PARTS,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="all-cores-at-once",
            title="The burst",
            script=L(
                novice=(
                    "Now a heavy job begins, one that uses every part of "
                    "the processor at once. For the first stretch the "
                    "processor runs flat out. In this twin it draws 60 "
                    "watts by itself and the whole machine draws 78, so "
                    "12 of the brick's 90 watts are spare. The fan above "
                    "the processor runs at full speed. We call this pace "
                    "100: it is as fast as the machine goes. Dell does "
                    "not publish the exact limits it gives the processor, "
                    "so the 60 watts is a stand-in. The sum is not: it "
                    "comes to 78, and 78 is under 90."
                ),
                standard=(
                    "An all-core job starts and the processor runs at its "
                    "short-term power limit: 60 W in this twin, with the "
                    "ledger at 78 W and headroom at 12 W. The blower is "
                    "at full duty and performance reads 100, the "
                    "reference for what follows. The 366H's listed base "
                    "power is 25 W; the limits Dell sets in this chassis "
                    "are not published, so the 60 W is illustrative. A "
                    "desktop-class processor would not fit this ledger, "
                    "which is why the part is a mobile one."
                ),
                expert=(
                    "Burst: pkg 60, system 78 of 90 W, headroom 12 W. "
                    "Perf 100. Limits unpublished."
                ),
            ),
            camera=frame("dc-in", "regulators", "soc", "cooling"),
            region_ids=["soc", "cooling"],
            layer_reveal=_PARTS,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-blower-sets-the-pace",
            title="Half an hour later",
            script=L(
                novice=(
                    "Thirty minutes on, the same job is still running. "
                    "The heatsink, the block of metal fins over the "
                    "processor, has absorbed all the heat it can, and "
                    "now the machine can use only as much power as one "
                    "fan can blow away. The processor eases back to 52 "
                    "watts and the work slows a little. How much is the "
                    "one measured number in this tour. Reviewers at "
                    "StorageReview ran a processor test in a loop for "
                    "half an hour, and it settled at 95 percent of its "
                    "first score. The brick is not what holds the "
                    "machine back here; 20 of its watts are unused. The "
                    "limit is heat, in a case the size of a paperback."
                ),
                standard=(
                    "Thirty minutes into the same job, the heatsink is "
                    "saturated and the package is held to what one "
                    "blower removes continuously: 52 W here, 70 W in "
                    "total, 20 W of headroom. Performance settles at 95. "
                    "That ratio is sourced: StorageReview's 30-minute "
                    "Cinebench loop went from 3,513 on the first pass to "
                    "3,352. The adapter has margin at this step, so the "
                    "binding limit is thermal. This is the trace's "
                    "longest stage, because sustained work is what the "
                    "ceiling applies to."
                ),
                expert=(
                    "Sustained: pkg 52, 70 of 90 W. Perf 0.954 of first "
                    "pass (StorageReview). Thermally bound, not adapter "
                    "bound."
                ),
            ),
            camera=frame("soc", "cooling", "sodimm-a", "sodimm-b"),
            region_ids=["cooling", "soc"],
            layer_reveal=_PARTS,
            trace_cursor=5,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The long job is still running, and the machine is using "
                        "70 watts of the 90 its power adapter can supply. Now some "
                        "devices are plugged into the USB ports, and they take 15 "
                        "watts to run. Where do you think those 15 watts come from?"
                    ),
                    standard=(
                        "The sustained job is drawing 70 W of the adapter's 90 W. "
                        "Bus-powered USB devices now take 15 W from the ports. "
                        "Where does that 15 W come from?"
                    ),
                    expert=(
                        "Sustained at 70 of 90 W; add 15 W of bus-powered USB "
                        "load. Source?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "From a separate supply for the USB ports. The adapter's "
                            "90 watts are only for the parts inside the box"
                        ),
                        standard=(
                            "From the ports' own supply, separate from the adapter's "
                            "90 W"
                        ),
                        expert=(
                            "Separate port budget"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "From the same adapter as everything else. The total goes "
                            "up to 85 watts of the 90 available"
                        ),
                        standard=(
                            "From the same adapter: the ledger rises to 85 W of 90 W"
                        ),
                        expert=(
                            "Same adapter: 85 of 90 W"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "From the processor's share. The machine slows the "
                            "processor down by 15 watts to make room for the devices"
                        ),
                        standard=(
                            "From the processor's share: the package is cut by 15 W to "
                            "make room"
                        ),
                        expert=(
                            "Package cut 15 W"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "A USB port is also a small power outlet, and what it "
                        "gives out comes from the adapter, just like the power for "
                        "the parts inside. The total rises to 85 watts against the "
                        "adapter's 90, which leaves 5 watts spare, so nothing is "
                        "over budget. The processor keeps its 52 watts. The 15 "
                        "watts are used up in the devices outside the box, so the "
                        "heat inside the case is still 70 watts. The wattages are "
                        "illustrative. The 90 watt rating is sourced."
                    ),
                    standard=(
                        "The ports share the adapter's budget. "
                        "A port is a power outlet, and what it delivers is drawn "
                        "from the adapter like any internal load. The ledger reads "
                        "package 52, memory 5, storage 5, platform 8 and ports 15: "
                        "85 W against a 90 W rating, with 5 W of headroom and "
                        "over-budget watts at zero. The 15 W is dissipated outside "
                        "the box, so chassis heat is 70 W. The rating is sourced; "
                        "the watts are illustrative."
                    ),
                    expert=(
                        "Ports draw from the adapter: 52 + 5 + 5 + 8 + 15 = 85 of "
                        "90 W, headroom 5 W, overBudgetWatts 0. Chassis heat 70 W. "
                        "Watts illustrative."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The brick is the budget",
            script=L(
                novice=(
                    "This is the tightest moment of the day. The heavy "
                    "job is still running, and now two portable drives "
                    "and a charging phone are plugged into the USB ports. "
                    "They have no power cords of their own. They take "
                    "their electricity from the computer, and the "
                    "computer takes it from the brick. Follow it across "
                    "the map: wall, brick, the socket on the case, the "
                    "parts inside, and back out through the USB ports. "
                    "Add up every share and the machine is drawing 85 "
                    "watts. The brick gives 90. Five are spare, and watts "
                    "over budget reads zero. That zero is worked out by "
                    "adding and comparing, on every step of the day. "
                    "Notice too that the 15 watts for the gadgets leave "
                    "the case again, so the fan has no extra heat to "
                    "handle."
                ),
                standard=(
                    "The day's peak. The sustained job continues and the "
                    "USB ports now deliver 15 W to bus-powered devices, "
                    "which comes out of the same adapter. The ledger "
                    "reads package 52, memory 5, storage 5, platform 8 "
                    "and ports 15: 85 W against a 90 W rating. Headroom "
                    "is 5 W, and over-budget watts, computed as the "
                    "excess of that sum over the rating, is zero, as it "
                    "is on every step. The 15 W is dissipated outside "
                    "the box, so chassis heat is 70 W. The rating is "
                    "sourced; the watts are illustrative; what the "
                    "firmware would do past the rating is not published "
                    "and not modelled."
                ),
                expert=(
                    "Peak: 52 + 5 + 5 + 8 + 15 = 85 of 90 W. Headroom "
                    "5 W, overBudgetWatts 0. Chassis heat 70 W."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["adapter", "dc-in", "soc", "usb-ports", "usb-devices"],
            layer_reveal=_PARTS,
            trace_cursor=6,
            duration_ms=36_000,
        ),
        # DCI-249: the numbers are app/usbc.py's; tests/test_usbc.py checks them.
        TourStep(
            id="the-cable-is-part-of-the-brick",
            title="On USB-C, the cable is part of the brick",
            script=L(
                novice=(
                    "There is another way to feed this computer: through "
                    "the USB-C socket on the back, from a 100 watt adapter "
                    "or a monitor. Then the cable matters too. An ordinary "
                    "USB-C cable carries 3 amps, and the adapter will not "
                    "push more through it, so 100 watts becomes 60 at most. "
                    "The moment you are looking at needs 85. With an "
                    "ordinary cable the supply would be about 27 watts "
                    "short. With a cable made for 5 amps it fits, with "
                    "about 11 watts spare. Nobody has published what the "
                    "computer does when its supply is too small, so this "
                    "tour only says how short it is."
                ),
                standard=(
                    "The rear Type-C port can take the machine's power "
                    "instead, and then the cable joins the budget. A USB-C "
                    "source offers more than 3 A only over a cable marked "
                    "for 5 A. On an ordinary cable a 100 W adapter stops at "
                    "60 W, and this 85 W step is about 27 W short. On a 5 A "
                    "cable at its allowed worst, the board gets about 96 W "
                    "and has 11 W spare. What the machine does on a short "
                    "supply is not published."
                ),
                expert=(
                    "USB-C, 100 W source, 85 W load: 3 A cable 27 W short; "
                    "5 A cable 11 W spare at worst-case IR drop, 20 V."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["adapter", "dc-in"],
            layer_reveal=_PARTS,
            trace_cursor=6,
            duration_ms=32_000,
        ),
        TourStep(
            id="what-the-ceiling-bought",
            title="What the ceiling bought",
            script=L(
                novice=(
                    "The job is done and the machine is asleep, drawing "
                    "about 2 watts. Look at the whole map once more. "
                    "Over the day the machine never asked the brick for "
                    "more than it could give: the most was 85 watts of "
                    "90. And it never ran a long job at full pace: it "
                    "held 95 percent. Those are the two ceilings. In "
                    "return, a full desktop that keeps its work on its "
                    "own drives fits in a case small enough to fix to "
                    "the back of a monitor. A big tower makes the "
                    "opposite trade: a power supply inside, room for a "
                    "graphics card, and a place on the floor."
                ),
                standard=(
                    "Sleep, at about 2 W. The day's accounts: a peak of "
                    "85 W against 90, over-budget watts zero on every "
                    "step, no AC-to-DC stage inside the chassis, and "
                    "sustained work at 95% of burst. That is the trade "
                    "in full. Laptop parts and an outside supply buy a "
                    "1.17-litre desktop that keeps its work locally; the "
                    "price is a ceiling on power and heat and no slot "
                    "for a graphics card. The Dell Pro Max Tower T2 twin "
                    "in this repo makes the opposite choice, and the "
                    "thin client twin uses the same chassis size to keep "
                    "nothing on the desk at all."
                ),
                expert=(
                    "Sleep 2 W. Day: peak 85 / 90 W, over budget 0, no "
                    "internal PSU, sustained 0.954."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["adapter"],
            layer_reveal=_EDGE,
            trace_cursor=7,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="pro-5-micro-tour",
        title="A day on a 90-watt adapter",
        intro=L(
            novice=(
                "A guided walk through one working day on a very small "
                "desktop computer, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one day's power ledger on a Dell "
                "Pro 5 Micro. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated power-ledger trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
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
