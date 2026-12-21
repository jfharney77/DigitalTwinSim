"""The narrated tour of the Dell Pro 5 Wireless ANC Headset (WL527): pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one battery pack across the map, from a new 750 mAh pack and
Dell's four run times, through a week, a charge and three years, to the day
it holds 80 % and is changed. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``pack-out-headset-stays``: the worn pack leaves, a
new one goes in, and the count of headsets replaced stays at zero. Every
claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. The peel goes from the outside in:

    0  what sits outside the headset: charger, stand, spare pack, hosts
    1  the pack in its bay
    2  the blocks that draw from the pack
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
from .models import HeadsetAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "pack-out-headset-stays"

_OUTSIDE = 0
_PACK = 1
_LOADS = 2


def layer_map(anatomy: HeadsetAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its zone so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.zone == "bay":
            layers[region.id] = _PACK
        elif region.zone == "headset":
            layers[region.id] = _LOADS
        else:
            layers[region.id] = _OUTSIDE
    return layers


#: No photographs: none of the product is licensed for this repo.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: HeadsetAnatomy) -> Tour:
    """The headset tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-headset-drawn-around-its-battery",
            title="A headset drawn around its battery",
            script=L(
                novice=(
                    "This is a map of a wireless office headset, drawn as "
                    "blocks. It is not a picture of the product. It shows "
                    "where electric charge comes from and where it goes. "
                    "On the left is where charge comes in: a USB-C socket "
                    "and a charging stand. In the middle, in a bay of its "
                    "own, is the battery pack. On the right are the parts "
                    "that use the charge, and beyond them the computer and "
                    "phone the headset talks to. At the bottom left is a "
                    "spare pack. The pack has a bay to itself because on "
                    "this headset Dell says the battery can be replaced."
                ),
                standard=(
                    "The Dell Pro 5 Wireless ANC Headset, WL527, as a block "
                    "diagram of where charge comes from and where it goes. "
                    "Charging on the left, the 750 mAh pack in its own bay, "
                    "the blocks that draw from it on the right, and a "
                    "replacement pack at the lower left. The pack is drawn "
                    "apart because Dell's tech specs say \"Battery "
                    "Replaceable: Yes\"."
                ),
                expert=(
                    "WL527 block map: charge in, 750 mAh pack in a bay, "
                    "loads, spare pack. Battery replaceable (Dell)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="seven-hundred-and-fifty",
            title="750 mAh, and what Dell does not say",
            script=L(
                novice=(
                    "Here is the pack. Dell says it is a lithium polymer "
                    "battery that holds 750 mAh, a measure of electric "
                    "charge. The level drawn inside the block shows how "
                    "much the pack can still hold, and today that is all "
                    "of it. Dell says nothing about how the pack ages: not "
                    "how many charges it is good for, and not how much it "
                    "fades in a year. Those are the numbers this twin has "
                    "to estimate, and it will say so each time."
                ),
                standard=(
                    "The pack: lithium polymer, 750 mAh, by Dell's tech "
                    "specs. The level in the block is the twin's estimate "
                    "of capacity left, at 100 % on day one. Dell publishes "
                    "the capacity and nothing about ageing: no cycle life "
                    "and no fade figure. Everything the twin says about "
                    "wear is its own estimate."
                ),
                expert=(
                    "750 mAh Li-polymer (Dell). No cycle life or fade "
                    "published; wear is the twin's estimate."
                ),
            ),
            camera=frame("pack", pad=8.0),
            region_ids=["pack"],
            layer_reveal=_PACK,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="four-run-times-one-pack",
            title="Four run times, one pack",
            script=L(
                novice=(
                    "Four blocks draw from the pack: the radio, the "
                    "speakers, the noise cancelling and the microphones. "
                    "Dell gives four run times on a full charge. Listening "
                    "lasts up to 95 hours with noise cancelling off and 60 "
                    "with it on. Calls last 55 hours with it off and 35 "
                    "with it on. Since it is the same pack every time, the "
                    "hours tell you how fast each kind of use drains it: "
                    "from about 8 milliamps for plain listening up to about "
                    "21 for a call with noise cancelling. Now take a week "
                    "the twin has made up, 20 hours of calls and 20 of "
                    "listening with noise cancelling on. It uses about "
                    "nine tenths of one full charge."
                ),
                standard=(
                    "Dell publishes four run times: listening up to 95 "
                    "hours with ANC off and 60 with it on, talk 55 and 35. "
                    "One pack at four average currents, 750 mAh over the "
                    "hours: 7.9, 12.5, 13.6 and 21.4 mA. The twin's assumed "
                    "week, 20 hours of calls and 20 of listening with ANC "
                    "on, takes about 679 mAh, 0.9 of a full cycle, which is "
                    "about 47 cycles a year. The hours are Dell's and the "
                    "week is not."
                ),
                expert=(
                    "95/60 h listen, 55/35 h talk: 7.9 to 21.4 mA. Assumed "
                    "week 679 mAh, 0.905 EFC, 47 a year."
                ),
            ),
            camera=frame("pack", "controller", "speakers", "anc", "mics"),
            region_ids=["pack", "controller", "speakers", "anc", "mics"],
            layer_reveal=_LOADS,
            trace_cursor=1,
            duration_ms=36_000,
        ),
        TourStep(
            id="charge-goes-back-in",
            title="Charge goes back in",
            script=L(
                novice=(
                    "What the week takes out, charging puts back. The "
                    "headset charges through its USB-C socket. Dell says "
                    "15 minutes gives up to 25 hours of use and a full "
                    "charge takes 105 minutes at most. There is also a "
                    "charging stand, sold separately. Every time charge "
                    "goes out and comes back, the pack wears very "
                    "slightly. The twin counts that wear by the total "
                    "charge that has passed through, so five small top-ups "
                    "count the same as one full charge."
                ),
                standard=(
                    "The pack is refilled over USB-C: by Dell's figures, "
                    "15 minutes for up to 25 hours, 105 minutes at most to "
                    "full, at 2.5 W. The HC527 stand is a separate "
                    "purchase. The twin counts wear as charge throughput, "
                    "in equivalent full cycles, so the pattern of top-ups "
                    "does not change its count."
                ),
                expert=(
                    "USB-C, 2.5 W, 105 min maximum (Dell). Wear counted as "
                    "throughput."
                ),
            ),
            camera=frame("usb-c", "stand", "pack"),
            region_ids=["usb-c", "stand", "pack"],
            layer_reveal=_LOADS,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="age-takes-more-than-use",
            title="Age takes more than use",
            script=L(
                novice=(
                    "Three years on, Dell's warranty ends. Here the twin "
                    "uses two estimates that are not Dell's. Each full "
                    "charge used costs the pack 0.04 % of its capacity, "
                    "and each year of age costs 2.5 % whether the headset "
                    "is used or not. After three years of that week the "
                    "pack has lost about 5.6 % to use and 7.5 % to age, "
                    "and holds about 87 %. Look at which number is bigger. "
                    "On an office week, the calendar wears this pack more "
                    "than the charger does."
                ),
                standard=(
                    "At three years Dell's warranty ends. The twin's fade "
                    "rule, 0.04 % per cycle and 2.5 % a year, both generic "
                    "estimates, has taken about 5.6 points for 141 cycles "
                    "and 7.5 for age: about 87 % is left. Age is the "
                    "larger share, and the pack has outlived the warranty."
                ),
                expert=(
                    "Year 3: 141 EFC, 5.6 % cycle + 7.5 % calendar lost, "
                    "86.9 % left (estimate)."
                ),
            ),
            camera=frame("pack", pad=8.0),
            region_ids=["pack"],
            layer_reveal=_LOADS,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="eighty-percent",
            title="Eighty percent",
            script=L(
                novice=(
                    "At about four and a half years the estimate reaches "
                    "80 %, a common point for calling a battery worn. The "
                    "pack has been through about 215 full charges. A "
                    "charge that once gave 95 hours of listening now gives "
                    "about 76, and calls with noise cancelling on are down "
                    "from 35 hours to about 28. Nothing else about the "
                    "headset has changed in this model. The speakers, the "
                    "microphones and the radio are as they were."
                ),
                standard=(
                    "At about 4.6 years the estimate crosses 80 %, the "
                    "end-of-life line the twin assumes. About 215 cycles; "
                    "8.6 points lost to cycling and 11.4 to age. A full "
                    "charge gives about 76 listening hours instead of 95, "
                    "and 28 hours of talk with ANC on instead of 35. Only "
                    "the pack has worn."
                ),
                expert=(
                    "4.56 y: 80 %, 215 EFC, 57 % of the fade calendar; run "
                    "times x 0.8 (estimate)."
                ),
            ),
            camera=frame("pack", "spare-pack"),
            region_ids=["pack"],
            layer_reveal=_LOADS,
            trace_cursor=5,
            duration_ms=28_000,
            # Spec 29: asked after this beat is narrated; the signature beat
            # that follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The battery now holds 80 % of what it held when "
                        "new, and the days between charges are getting "
                        "shorter. On this headset, what gets replaced?"
                    ),
                    standard=(
                        "The pack is at 80 % of rated capacity. On the "
                        "WL527, what is replaced?"
                    ),
                    expert="Pack at 80 %. What is replaced?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The whole headset: the battery is sealed "
                            "inside, so a worn battery means a new headset"
                        ),
                        standard="The headset: the battery is sealed in",
                        expert="The headset",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The pack only: it comes out, a new one goes "
                            "in, and no headset is replaced"
                        ),
                        standard=(
                            "The pack only: a new one goes in and no "
                            "headset is replaced"
                        ),
                        expert="The pack only; no headset",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Nothing: a longer charge brings the full 95 "
                            "hours back"
                        ),
                        standard="Nothing: a full charge restores 95 hours",
                        expert="Nothing; recharge restores it",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Dell's page for this headset says Battery "
                        "Replaceable, Yes, and lists the replacement as a "
                        "part, the HB727. So the pack is changed and the "
                        "headset stays. Charging cannot undo the wear, "
                        "because the pack itself now holds less. When the "
                        "pack reaches 80 % is the twin's estimate. That it "
                        "can be changed is Dell's statement."
                    ),
                    standard=(
                        "Dell's tech specs state Battery Replaceable: Yes "
                        "and list the HB727 replacement pack, so the pack "
                        "is the part that is changed. Fade is lost "
                        "capacity, which charging does not restore. The "
                        "timing is the twin's estimate; the replaceability "
                        "is Dell's."
                    ),
                    expert=(
                        "Dell: replaceable, part HB727. Fade is not "
                        "recovered by charging. Timing is the twin's."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The pack comes out and the headset stays",
            script=L(
                novice=(
                    "This is the moment the twin was built to show. The "
                    "worn pack comes out of its bay, and the replacement "
                    "goes in. Dell names the part: a 750 mAh replacement "
                    "battery, model HB727. Count what was bought to get a "
                    "fresh battery. One pack. No headset. On a headset "
                    "whose battery is sealed in, the same worn battery "
                    "would mean buying the whole headset again or putting "
                    "up with shorter days. Dell's pages read for this twin "
                    "do not give the pack's price or the steps for "
                    "changing it, so the twin gives neither."
                ),
                standard=(
                    "The signature step. The pack that wore is the part "
                    "that leaves: Dell's page says \"Battery Replaceable: "
                    "Yes\" and lists the Dell 750 mAh replacement battery, "
                    "HB727. The old pack goes out at 80 %, the twin's line "
                    "for a worn pack, and the drivers, "
                    "microphones, radio and frame stay in service. "
                    "Headsets replaced for a battery: none. The HB727's "
                    "price and the swap procedure were not on the pages "
                    "read and are not stated."
                ),
                expert=(
                    "Pack out at the assumed 80 %, HB727 in (Dell part). Headsets "
                    "replaced 0. Price and procedure unpublished."
                ),
            ),
            camera=frame("spare-pack", "pack"),
            region_ids=["spare-pack", "pack"],
            layer_reveal=_LOADS,
            trace_cursor=6,
            duration_ms=36_000,
        ),
        TourStep(
            id="same-headset-second-pack",
            title="The same headset on its second pack",
            script=L(
                novice=(
                    "Back to the whole map. The headset is four and a half "
                    "years old and its battery is new: 750 mAh again, and "
                    "Dell's full run times again. Two packs have been "
                    "fitted and no headset has been replaced. To sum up "
                    "whose numbers these were: the capacity, the run "
                    "times, the charging figures and the fact that the "
                    "battery can be changed are Dell's. The week of use, "
                    "the rate of wear and the 80 % line are this twin's "
                    "estimates, and the planner on the main page lets you "
                    "try other weeks."
                ),
                standard=(
                    "The whole map again, with pack two at 750 mAh and "
                    "Dell's rated run times in a headset four and a half "
                    "years old. Packs fitted: two. Headsets replaced: "
                    "none. Capacity, run times, charging and "
                    "replaceability are Dell's; the week, the fade rule "
                    "and the 80 % line are the twin's, and the planner "
                    "takes other weeks and the rest of the line."
                ),
                expert=(
                    "Pack 2 at 750 mAh. Packs fitted 2, headsets replaced "
                    "0. Fade and week assumed."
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
        id="wl527-tour",
        title="One pack's life",
        intro=L(
            novice=(
                "A guided walk through the life of one headset battery, "
                "from new to the day it is changed, narrated beat by beat. "
                "Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one pack's life in a headset "
                "whose pack can be changed. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated pack trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: HeadsetAnatomy) -> TourResponse:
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
