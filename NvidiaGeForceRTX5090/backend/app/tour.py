"""The narrated tour of the NVIDIA GeForce RTX 5090 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the card's power map, peel it from what is outside
the card (supply, motherboard, cable) through the connector row to the
parts on the card, pin the trace at the moments that carry the story, and
narrate each one. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``sense-pins-set-the-limit``: the card reads SENSE0
and SENSE1 and knows its ceiling while the connector is still carrying
nothing. Every claim the scripts make is one the engine, the anatomy or the
tests already make; each beat's ``trace_cursor`` is the step whose
description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  outside the card: the supply, the motherboard, the cable
    1  where power enters: the six 12 V pins, the sense pins, the slot
    2  on the card: input plane, power logic, regulators, GPU, memory, cooler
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
from .models import CardAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "sense-pins-set-the-limit"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="plug-16-pin",
        url="/photos/plug-16-pin-1600.webp",
        caption=(
            "The 16-pin plug, end on: twelve large power contacts in two rows and"
            " four small sideband contacts in a short row of their own, two of "
            "which are the sense pins. This is the 12VHPWR end of the adapter "
            "NVIDIA shipped with RTX 4090 cards; the 12V-2x6 revision the RTX "
            "5090 uses changed the socket on the card, not this layout."
        ),
        credit="Benlisquare · CC BY-SA 4.0 · Wikimedia Commons",
    ),
    TourPhoto(
        id="rtx5090-socket",
        url="/photos/rtx5090-socket-1600.webp",
        caption=(
            "The long edge of an RTX 5090 (a Palit GameRock), the edge that faces"
            " the side of the case. The card's one 12V-2x6 socket is in the notch"
            " at the centre. Everything the card draws beyond the slot's 75 W "
            "arrives there, and the sense pins are read there."
        ),
        credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
    ),
    TourPhoto(
        id="rtx5090-palit-card",
        url="/photos/rtx5090-palit-card-1600.webp",
        caption=(
            "A GeForce RTX 5090 as sold: a Palit GameRock, a partner card, not "
            "NVIDIA's Founders Edition. Nearly all of what you see is cooler; the"
            " 16-pin socket is in the notch on the top edge."
        ),
        credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "plug-16-pin": ["cable", "sense0", "sense1"],
    "rtx5090-socket": ["pin-1", "pin-2", "pin-3", "pin-4", "pin-5", "pin-6", "sense0", "sense1"],
    "rtx5090-palit-card": ["cooler"],
}

_OUTSIDE = 0
_ENTRY = 1
_CARD = 2

_PINS = [f"pin-{i}" for i in range(1, 7)]


def layer_map(anatomy: CardAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"supply", "board", "cable"}:
            layers[region.id] = _OUTSIDE
        elif region.kind in {"powerpin", "sense", "slot"}:
            layers[region.id] = _ENTRY
        else:
            layers[region.id] = _CARD
    return layers


def build_tour(anatomy: CardAnatomy) -> Tour:
    """The RTX 5090 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-card-drawn-by-its-power",
            title="A graphics card, drawn by where its power comes in",
            script=L(
                novice=(
                    "This is the GeForce RTX 5090, the most powerful "
                    "graphics card NVIDIA sells for home PCs. We are "
                    "looking at a map, not a photograph, and the map is "
                    "drawn by where the electricity goes. At the bottom is "
                    "the PC's power supply. Power enters the card in the "
                    "middle of the picture, and the parts that use it are "
                    "above, with the cooler across the top. The card can "
                    "use 575 watts. The slot it sits in can give 75 at "
                    "most. So the question for this tour is how the rest "
                    "gets in, and how the card knows how much it may take. "
                    "The card is in its slot, the PC is off, and no cable "
                    "is attached."
                ),
                standard=(
                    "The GeForce RTX 5090, drawn as a power map. The supply "
                    "is along the bottom, the card's two feeds above it, "
                    "then the input plane, regulators and power logic, then "
                    "the GPU, memory and outputs, with the cooler on top. "
                    "NVIDIA rates the card at 575 W and a PCIe slot is good "
                    "for 75 W, so everything turns on the other feed: one "
                    "16-pin connector. The card is seated, the PC is off, "
                    "and the cable is not connected."
                ),
                expert=(
                    "RTX 5090 power map: PSU, two feeds, input plane, VRM, "
                    "load, cooler. 575 W TGP vs 75 W slot. Seated, off."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-plug-sixteen-pins",
            title="One plug, sixteen pins",
            script=L(
                novice=(
                    "The cable goes in. It ends in one plug with sixteen "
                    "pins. Six bring power in at 12 volts, six carry it "
                    "back, and four are small signal pins. Look at the two "
                    "drawn on the right, a little shorter than the others. "
                    "These are the sense pins. They carry no power. They "
                    "are made short on purpose so that they touch last: if "
                    "the plug is only part-way in, the power pins may be "
                    "touching but the sense pins are not, and the card "
                    "reads that as no power allowed."
                ),
                standard=(
                    "The 12V-2x6 cable is seated: six 12 V pins, six "
                    "grounds, four sideband pins. Two of the sideband pins "
                    "are SENSE0 and SENSE1, drawn shorter than the power "
                    "pins because they are. Compared with the earlier "
                    "12VHPWR connector the sense pins are 1.25 mm shorter "
                    "and the power pins 0.25 mm longer, so sense mates "
                    "last and a partly inserted plug reads open/open, "
                    "which is zero watts. Nothing flows yet."
                ),
                expert=(
                    "12V-2x6 mated: 6 x 12 V, 6 x GND, 4 sideband. Sense "
                    "pins last-mate; open/open = 0 W. No current."
                ),
            ),
            camera=frame("cable", "sense0", "sense1", *_PINS),
            region_ids=["cable", "sense0", "sense1"],
            layer_reveal=_ENTRY,
            trace_cursor=1,
            duration_ms=30_000,
            photo_id="plug-16-pin",
        ),
        TourStep(
            id="the-slot-wakes-the-card",
            title="The slot wakes the card",
            script=L(
                novice=(
                    "The power button. The supply starts and the "
                    "motherboard passes a few watts to the card through "
                    "the slot, the narrow block on the left. That is "
                    "enough to wake the small control chips on the card. "
                    "The big cable has 12 volts waiting on it, but the "
                    "card takes nothing from it yet. First it has a "
                    "question to ask."
                ),
                standard=(
                    "Rails up. The card's power logic starts on about 4 W "
                    "from the slot (illustrative). The connector has 12 V "
                    "on its pins and carries nothing, and the limit in "
                    "force is still zero. The slot is drawn an eighth as "
                    "wide as the six-pin span because 75 W is an eighth "
                    "of 600 W. The start-up order is the twin's reading; "
                    "NVIDIA does not publish it."
                ),
                expert=(
                    "Rails up; logic on ~4 W slot power; connector idle, "
                    "limit 0. Order is the twin's reading."
                ),
            ),
            camera=frame("pcie-slot", "board", "controller", "psu"),
            region_ids=["psu", "board", "pcie-slot", "controller"],
            layer_reveal=_CARD,
            trace_cursor=2,
            duration_ms=26_000,
            # Spec 29: asked after this beat is narrated; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The card's power logic is awake. In a moment it will read the "
                        "two small sense pins in the plug, and on this cable both are "
                        "wired to ground, which is the code for a 600-watt cable. The "
                        "PC's software has not set the card up yet. How much power do "
                        "you think the card will be allowed to take through the plug "
                        "straight away?"
                    ),
                    standard=(
                        "The power logic is about to sample the sense pins, and on this "
                        "cable both are grounded: the 600 W code. Software has not "
                        "configured the card yet. What limit is in force straight away?"
                    ),
                    expert=(
                        "Sense reads ground/ground, card not yet configured: limit in "
                        "force?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The full 600 watts at once, because the pins say that is what "
                            "the cable can deliver"
                        ),
                        standard=(
                            "600 W at once: the sense code is the limit from the moment it "
                            "is read"
                        ),
                        expert=(
                            "600 W immediately"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "375 watts for now. That is the lower figure allowed at "
                            "start-up, and the 600 watts applies only after the PC's "
                            "software has set the card up"
                        ),
                        standard=(
                            "375 W for now: the power-up figure, with 600 W sustained once "
                            "software configures the card"
                        ),
                        expert=(
                            "375 W power-up; 600 W after configuration"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Nothing through the plug yet. The card has to live on the 75 "
                            "watts from the slot until the PC's software has set it up"
                        ),
                        standard=(
                            "Nothing through the connector: the card is held to the slot's "
                            "75 W until software configures it"
                        ),
                        expert=(
                            "Zero on the connector; slot 75 W only"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The power logic reads the two sense pins and finds both wired "
                        "to ground. In the table for this plug, that means 600 watts "
                        "for steady running and 375 watts at start-up, until software "
                        "sets the card up. So the limit in force is now 375 watts, "
                        "while the current through the plug is still zero. The ceiling "
                        "exists before the load does. The pins carry a statement and no "
                        "current, and that statement was fixed when the power supply "
                        "and its cable were made."
                    ),
                    standard=(
                        "The power logic samples SENSE0 and SENSE1: both grounded. In "
                        "the 12V-2x6 table that is 600 W sustained and 375 W at "
                        "power-up, until software configures the card. The limit in "
                        "force is now 375 W and the connector current is still zero: "
                        "the ceiling exists before the load. The sense pins carry a "
                        "statement, not current, and the statement was fixed when the "
                        "supply and its cable were made."
                    ),
                    expert=(
                        "Ground/ground: 600 W sustained, 375 W at power-up until "
                        "configured. Active limit 375 W with zero connector current; "
                        "the ceiling precedes the load."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The sense pins set the limit",
            script=L(
                novice=(
                    "This is the moment the whole design rests on. The "
                    "card looks at the two sense pins. In this cable both "
                    "are wired to ground, and that means the cable can "
                    "deliver 600 watts. One grounded would mean 450 or "
                    "300. Joined to each other, 150. Neither connected, "
                    "nothing at all. While the PC is still starting up the "
                    "ceiling is lower, 375 watts. Notice the order. The "
                    "card knows its ceiling now, and it has not yet taken "
                    "a single watt through the cable. Notice also what "
                    "kind of answer it got. The pins were wired this way "
                    "when the supply and its cable were built. It is a "
                    "label, not a check of the cable."
                ),
                standard=(
                    "The power logic samples SENSE0 and SENSE1: both "
                    "grounded. In the 12V-2x6 table that is 600 W "
                    "sustained and 375 W at power-up, until software "
                    "configures the card. The other codes give 450, 300 "
                    "and 150 W, and both open gives zero. The limit in "
                    "force is now 375 W and the connector current is "
                    "still zero: the ceiling exists before the load. The "
                    "sense pins sit under the power logic and outside the "
                    "power plane in this drawing because they carry a "
                    "statement, not current, and the statement was fixed "
                    "when the supply and its cable were made."
                ),
                expert=(
                    "Sense GND/GND: 600 W sustained, 375 W initial; limit "
                    "set at zero connector current. A strap, not a "
                    "measurement."
                ),
            ),
            camera=frame("sense0", "sense1", "controller", "cable"),
            region_ids=["sense0", "sense1", "controller", "cable"],
            layer_reveal=_CARD,
            trace_cursor=3,
            duration_ms=40_000,
        ),
        TourStep(
            id="the-connector-takes-the-load",
            title="The connector takes the load",
            script=L(
                novice=(
                    "The PC has started, the card's software has loaded, "
                    "and the full 600 watt ceiling applies. Now a game "
                    "begins. Watch the two feeds. The slot stays at about "
                    "12 watts. The six power pins of the plug take "
                    "everything else: 318 watts at this point, and "
                    "climbing. The six pins meet in one bar of copper "
                    "just above them, and from there the power goes to "
                    "the circuits that convert it for the processor."
                ),
                standard=(
                    "With the driver loaded the 600 W figure is in force, "
                    "and a game loads the card. Mid-ramp it draws about "
                    "330 W: the slot holds at 12 W and the connector "
                    "carries 318 W, 26.5 A. The six pins join in a single "
                    "12 V plane, and the regulators above convert that to "
                    "about 1 V for the GPU, losing some as heat. Card "
                    "equals slot plus connector, exactly, on every step."
                ),
                expert=(
                    "Driver up, 600 W limit. Ramp ~330 W: slot 12 + "
                    "connector 318 (26.5 A) into one plane, then VRM."
                ),
            ),
            camera=frame("pcie-slot", "input-plane", "vrm", *_PINS),
            region_ids=["pcie-slot", "input-plane", "vrm", *_PINS],
            layer_reveal=_CARD,
            trace_cursor=6,
            duration_ms=30_000,
            photo_id="rtx5090-socket",
        ),
        TourStep(
            id="full-power-under-the-limit",
            title="Full power, under the limit",
            script=L(
                novice=(
                    "Full power: 575 watts. Twelve come through the slot "
                    "and 563 through the one plug. The ceiling is 600, so "
                    "the card is 37 watts under it and the counter of "
                    "sustained watts above the limit, averaged over a "
                    "second, reads zero. If this had been a "
                    "450 watt cable, a card that ignored the sense pins "
                    "would be 113 watts over. Testers report that RTX "
                    "5090 cards from other makers hold themselves to 450 "
                    "instead and run a little slower."
                ),
                standard=(
                    "The card reaches NVIDIA's 575 W: 12 W from the slot "
                    "and 563 W through the connector, 37 W under the "
                    "600 W limit, zero sustained above it. The counter is a "
                    "subtraction, and against a 450 W sense code the same "
                    "563 W would be 113 W over. ComputerBase's tests of "
                    "two partner cards found an RTX 5090 on a 450 W cable "
                    "capping itself there. "
                    "All of it leaves through the cooler as heat."
                ),
                expert=(
                    "575 = slot 12 + connector 563; limit 600, headroom "
                    "37, sustained above 0. Ignoring a 450 W strap: +113."
                ),
            ),
            camera=frame("input-plane", "vrm", "gpu", "gddr7", "outputs", "cooler", *_PINS),
            region_ids=["input-plane", "vrm", "gpu", "gddr7", "outputs", "cooler", *_PINS],
            layer_reveal=_CARD,
            trace_cursor=7,
            duration_ms=34_000,
            photo_id="rtx5090-palit-card",
        ),
        TourStep(
            id="six-pins-one-measurement",
            title="Six pins, one measurement",
            script=L(
                novice=(
                    "Three hours later, nothing has changed, and this is "
                    "the part to be honest about. The sense pins gave a "
                    "total. Six pins share that total. If they share "
                    "evenly, each carries about 7.8 amps, and each is "
                    "rated for 9.2, which is not much to spare. But look "
                    "at the bar above the pins. On NVIDIA's own version "
                    "of this card the six pins are joined there, and the "
                    "card measures only what comes out of the join. If "
                    "two pins are making good contact and four are not, "
                    "the two carry nearly everything and get hot, and the "
                    "card sees a perfectly normal total. One engineer "
                    "measured more than 22 amps in two wires of a used "
                    "cable. Seat the plug fully, and use a cable in good "
                    "condition."
                ),
                standard=(
                    "Three hours at 563 W on the connector: 46.92 A, zero "
                    "sustained above the limit throughout. This is the longest "
                    "stage because it is where the cost sits. On an even "
                    "share each pin carries 7.82 A against a 9.2 A "
                    "rating, a margin of 1.18, and evenness is assumed. "
                    "As the published board analyses describe the "
                    "Founders Edition, the six pins join in one plane and "
                    "current is measured after the join, so the card "
                    "measures none of the six individually. der8auer "
                    "measured over 22 A in two wires and about 2 A in the "
                    "others on a Founders Edition with a used cable. The "
                    "sense pins bound the total. They do not see the "
                    "share."
                ),
                expert=(
                    "3 h, 46.92 A, sustained above 0. 7.82 A/pin even vs 9.2 A "
                    "(1.18). FE merges pins before measuring: 0 of 6 "
                    "observed."
                ),
            ),
            camera=frame("input-plane", *_PINS, pad=3.0),
            region_ids=["input-plane", *_PINS],
            layer_reveal=_CARD,
            trace_cursor=8,
            duration_ms=40_000,
        ),
        TourStep(
            id="the-limit-was-kept",
            title="The limit was kept",
            script=L(
                novice=(
                    "The game ends and the card rests. Look back over the "
                    "whole story. The card learned its ceiling before it "
                    "took anything through the cable, and averaged over a "
                    "second it never went above it. That is what the two small pins are for, "
                    "and they did their job. What they cannot do is watch "
                    "the six power pins one by one. That part is left to "
                    "a well-made cable, pushed all the way in."
                ),
                standard=(
                    "Back to idle. Across the trace the card's power was "
                    "always slot plus connector, the limit was known "
                    "before the first connector watt, headroom never fell "
                    "below 37 W and the counter of sustained excess never "
                    "left zero. The "
                    "number of pins measured individually was also zero, "
                    "which is the limit of the idea: one connector, one "
                    "stated total, and a share between six contacts that "
                    "this card takes on trust."
                ),
                expert=(
                    "Idle. Sustained above 0 throughout, min headroom 37 W. Per-pin "
                    "share never observed."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="geforce-rtx-5090-tour",
        title="Inside a GeForce RTX 5090, by the one connector that feeds it",
        intro=L(
            novice=(
                "A guided walk through the graphics card as it is plugged "
                "in, switched on and loaded, counting the watts at every "
                "step. Sit back and watch, or pause and click anything to "
                "look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the card's power input, from the "
                "cable going in to hours at full power. Watch it play, or "
                "pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated power-input walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: CardAnatomy) -> TourResponse:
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
