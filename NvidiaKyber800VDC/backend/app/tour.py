"""The narrated tour of NVIDIA's 800 VDC power path, as pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera along the megawatt's path from the grid to a GPU, peel
the map from the building and the row, to the rack's conductors, to the
converters and chips at the load, pin the energisation trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``same-megawatt-fewer-amps``: at full load the 800 V
busbar carries 1,250 A where the same megawatt at 54 V would need about
18,519 A. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``PathAnatomy`` is unchanged:

    0  the building and the row: grid, rectifier, protection, busway,
       storage
    1  the rack's conductors, real and counterfactual: feed, busbar, and
       the two dashed 54 V blocks
    2  the load end: the 64:1 converter, the regulator, the GPUs
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import PathAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "same-megawatt-fewer-amps"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="gb200-nvl72-rack",
        url="/photos/gb200-nvl72-rack-1280.webp",
        caption=(
            "Not a Kyber rack, which is announced and not in service: a GB200 "
            "NVL72 rack as built today. The four dark rows of fan-faced modules "
            "near the top are power shelves, the AC-to-DC stage that 800 V DC "
            "distribution moves out of the rack."
        ),
        credit="Pokiiri · CC BY-SA 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "gb200-nvl72-rack": ["ghost-shelf"],
}

_OUTSIDE = 0
_CONDUCTORS = 1
_LOAD = 2


def layer_map(anatomy: PathAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"dcdc", "vrm", "load"}:
            layers[region.id] = _LOAD
        elif region.kind in {"feed", "busbar", "ghost"}:
            layers[region.id] = _CONDUCTORS
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: PathAnatomy) -> Tour:
    """The 800 VDC tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-megawatt-rack",
            title="A megawatt rack, and nothing switched on",
            script=L(
                novice=(
                    "This drawing follows electricity from the grid, on "
                    "the left, to a rack of AI chips, on the right. The "
                    "rack will need a million watts, about what a thousand "
                    "homes use. NVIDIA has announced a new way to deliver "
                    "that much power: send it at 800 volts of direct "
                    "current. It is a design for racks that are not yet in "
                    "everyday use. NVIDIA planned it for a rack called "
                    "Kyber in 2027, and reports in 2026 said Kyber had "
                    "slipped to 2028. Right now nothing is switched on. "
                    "The dashed shapes are parts this design does not "
                    "have. We will come back to them."
                ),
                standard=(
                    "This is NVIDIA's 800 volt DC power architecture, "
                    "drawn as one megawatt's path from the grid to a GPU. "
                    "Three zones, left to right: the facility, the row, "
                    "and the rack. NVIDIA announced it in May 2025 for "
                    "the Kyber rack and dated volume production to 2027. "
                    "Reports in July 2026 put Kyber in 2028, so this "
                    "models an announced design. Everything is "
                    "de-energised. The two dashed blocks in the rack are "
                    "the 54 volt design's parts, drawn where they would "
                    "have been."
                ),
                expert=(
                    "NVIDIA 800 VDC, grid to GPU, three zones. Announced "
                    "for Kyber; 2027 per NVIDIA, 2028 per reports. Dashed "
                    "blocks are the 54 V counterfactual. De-energised."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="ac-ends-at-the-perimeter",
            title="The alternating current ends at the building's edge",
            script=L(
                novice=(
                    "Power arrives from the grid as alternating current, "
                    "the kind in a wall socket, at a high voltage. One "
                    "large machine, a rectifier, turns it into direct "
                    "current at 800 volts. That is the only time this "
                    "happens on the whole path, and it happens here, in "
                    "the building, not in the rack. In data centres today "
                    "the alternating current runs all the way to each "
                    "rack, and gets converted back and forth several "
                    "times before it arrives."
                ),
                standard=(
                    "Medium-voltage AC arrives, 13.8 kilovolts in NVIDIA's "
                    "example, and is rectified once to 800 volts DC. This "
                    "is the only AC-to-DC conversion on the path, and it "
                    "is in the facility. NVIDIA is weighing conventional "
                    "rectifiers and solid-state transformers for it. In "
                    "the first step, expected from the second half of "
                    "2026, the same conversion is done by a power rack "
                    "standing in the row of an ordinary AC building. "
                    "Either way, the compute rack never sees AC."
                ),
                expert=(
                    "13.8 kV AC rectified once to 800 VDC, facility zone. "
                    "Rectifier or SST; an in-row power rack in the 2H "
                    "2026 hybrid step. No AC reaches the compute rack."
                ),
            ),
            camera=frame("grid", "rectifier", pad=5.0),
            region_ids=["grid", "rectifier"],
            layer_reveal=_OUTSIDE,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="direct-current-has-no-zero",
            title="Direct current never passes through zero",
            script=L(
                novice=(
                    "This is the slow part, and it is the price of the "
                    "idea. Alternating current falls to zero many times a "
                    "second, and a switch can use that moment to cut the "
                    "circuit cleanly. Direct current never falls to zero, "
                    "so a fault at 800 volts can keep an electric arc "
                    "burning. Before the bar over the racks is made live, "
                    "the system checks that no current is leaking to the "
                    "metal frame, raises the voltage gently, and only "
                    "then closes the switch. NVIDIA says this area still needs invention. The order of "
                    "the steps follows an industry paper from 2026, and the "
                    "timings are this model's own."
                ),
                standard=(
                    "The longest stage in the trace, and the honest cost "
                    "of high-voltage DC. AC crosses zero twice a cycle, "
                    "which helps a breaker put out its arc. DC does not. "
                    "So before the bus goes live, insulation is measured "
                    "from each conductor to earth, the bus is precharged "
                    "through a resistor, and then the contactor closes. "
                    "NVIDIA expects ordinary DC breakers in the first systems "
                    "and solid-state breakers later, and says protection and "
                    "fault detection still need innovation. NVIDIA publishes no "
                    "bring-up sequence. This one follows the outline in the "
                    "Open Compute Project's 2026 white paper, with this twin's "
                    "timings."
                ),
                expert=(
                    "No current zero in DC. Insulation check, precharge, "
                    "close: max dwell. Protection is NVIDIA's stated open area; sequence per "
                    "OCP's LVDC paper v1.1.0, timings the twin's."
                ),
            ),
            camera=frame("rectifier", "protection", "busway", pad=3.0),
            region_ids=["rectifier", "protection", "busway"],
            layer_reveal=_OUTSIDE,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-breakers-race",
            title="The breaker's race",
            script=L(
                novice=(
                    "What does that breaker have to beat? The bar has "
                    "capacitors on it, parts that store electricity to "
                    "keep the voltage steady. If the bar is shorted, they "
                    "empty into the short. The current does not jump. It "
                    "climbs like a ramp, and the ramp's steepness is the "
                    "voltage divided by a property of the wiring called "
                    "inductance. An electronic breaker cuts in a few "
                    "millionths of a second after the current passes its "
                    "limit, part-way up the ramp. So it is racing the "
                    "ramp, not the size of the capacitors. A breaker with "
                    "moving contacts is thousands of times slower, and by "
                    "then the capacitors have emptied. The DC fault page "
                    "works this through. Every number there is this "
                    "model's estimate, because NVIDIA has published none."
                ),
                standard=(
                    "What the breaker is racing. A short on this bus is "
                    "fed first by the bus capacitors, and the current "
                    "rises at the bus voltage divided by the loop's "
                    "inductance. A solid-state breaker that trips at a "
                    "threshold and opens a few microseconds later "
                    "interrupts the threshold plus that slope times its "
                    "delay. The size of the capacitor bank is not in "
                    "that sum. A breaker that takes milliseconds opens "
                    "after the capacitors have emptied into the fault. "
                    "The race is against V over L, not against the "
                    "capacitor. The DC fault page puts numbers on it, "
                    "all of them this twin's estimates: NVIDIA publishes "
                    "no circuit values for Kyber."
                ),
                expert=(
                    "Fault di/dt = V/L. SSCB: I_open ≈ I_trip + (V/L)τ, "
                    "no C in it. Millisecond devices pass ½CV². The race "
                    "is against V/L. Numbers on the fault page are the "
                    "twin's estimates."
                ),
            ),
            camera=frame("protection", "busway", pad=3.0),
            region_ids=["protection", "busway"],
            layer_reveal=_OUTSIDE,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="storage-on-the-bus",
            title="Storage joins the bus with nothing in between",
            script=L(
                novice=(
                    "The bar over the row is now live at 800 volts, and "
                    "energy storage hangs from it. AI chips change how "
                    "much power they use in a fraction of a second, and "
                    "the storage smooths that out so the grid sees a "
                    "steady draw. Batteries and capacitors store direct "
                    "current, and the bar carries direct current, so "
                    "they connect without converting anything. Today's "
                    "backup systems convert every watt to direct current "
                    "and back again, all the time."
                ),
                standard=(
                    "The busway is at 800 volts and storage attaches "
                    "directly. NVIDIA's white paper has rack power swinging between about "
                    "30 and 100 percent, and layers the answer by timescale: "
                    "capacitors near the rack, then a mix of technologies, then "
                    "batteries. On a DC bus none of them needs an "
                    "inverter, so this path has no double-conversion UPS. "
                    "The 54 volt ledger carries that UPS as two "
                    "conversions. NVIDIA's busway claims, 85 percent more "
                    "power per conductor and 45 percent less copper, "
                    "compare with 415 volt AC."
                ),
                expert=(
                    "Busway live; DC-coupled storage, no double-conversion "
                    "UPS. NVIDIA's 85%/45% busway claims are against "
                    "415 VAC."
                ),
            ),
            camera=frame("busway", "storage", pad=4.0),
            region_ids=["busway", "storage"],
            layer_reveal=_OUTSIDE,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="no-power-shelf-in-the-rack",
            title="Into the rack, and no power shelf",
            script=L(
                novice=(
                    "Power enters the rack on two conductors, still as "
                    "direct current. Look at the dashed box at the "
                    "bottom. In today's racks that space holds shelves of "
                    "power supplies that turn alternating current into "
                    "direct current. NVIDIA says a rack this powerful "
                    "would need so many of them that no room would be "
                    "left for the chips. In this design there are none. "
                    "The counter of AC-to-DC conversions inside the rack "
                    "reads zero, and for the 54 volt design it reads one."
                ),
                standard=(
                    "The two-conductor feed is live and the rack busbar "
                    "is at 800 volts. The dashed block at the bottom is "
                    "what is missing: the AC-to-DC power shelves. NVIDIA "
                    "says today's racks use up to eight, and that at a "
                    "megawatt on 54 volts they would take up to 64 rack "
                    "units. The hero counter is counted from the stage "
                    "table: AC-to-DC conversions inside the rack is zero "
                    "here and one in the counterfactual."
                ),
                expert=(
                    "Feed and busbar at 800 V. No PSU shelves; in-rack "
                    "AC/DC counted from the stage table: 0, cf 1."
                ),
            ),
            camera=frame("rack-feed", "rack-busbar", "ghost-shelf", pad=2.0),
            region_ids=["rack-feed", "rack-busbar", "ghost-shelf"],
            layer_reveal=_CONDUCTORS,
            trace_cursor=5,
            duration_ms=26_000,
            photo_id="gb200-nvl72-rack",
        ),
        TourStep(
            id="sixty-four-to-one",
            title="Sixty-four to one, beside the chips",
            script=L(
                novice=(
                    "Chips cannot use 800 volts. They run on less than "
                    "one. So right beside them a converter divides the "
                    "voltage by 64, to about 12 volts, and a small "
                    "regulator at each chip does the rest. Dividing the "
                    "voltage multiplies the current, so very large "
                    "currents do exist in this rack, but only for the "
                    "last few centimetres. The chips are idling now, and "
                    "the copper bar carries 375 amps."
                ),
                standard=(
                    "The GPUs come up at light load, 300 kilowatts. "
                    "Beside them a 64 to 1 converter takes 800 volts to "
                    "12 in one stage, as NVIDIA's white paper describes it, and a regulator at each chip makes the "
                    "core voltage. The placement is the point. The ratio "
                    "multiplies current by 64, so the kiloamps exist only "
                    "between this converter and the silicon. The busbar "
                    "carries 375 amps."
                ),
                expert=(
                    "300 kW. 64:1 to 12 V at the load (NVIDIA's white paper), then VRM. High current only past the converter. 375 A on "
                    "the busbar."
                ),
            ),
            camera=frame("dcdc", "vrm", "gpu", pad=3.0),
            region_ids=["dcdc", "vrm", "gpu"],
            layer_reveal=_LOAD,
            trace_cursor=6,
            duration_ms=26_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next the rack goes to full power, one megawatt. "
                        "The metal bar that feeds it runs at 800 volts. "
                        "Today's racks run their bar at 54 volts. For the "
                        "same megawatt, how much more current do you "
                        "think the 54 volt bar would have to carry?"
                    ),
                    standard=(
                        "Full load is next: one megawatt on the 800 volt "
                        "busbar. How much more current would the same "
                        "megawatt need on a 54 volt busbar?"
                    ),
                    expert=(
                        "1 MW: busbar current at 54 V relative to 800 V?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "About the same. The rack uses a megawatt "
                            "either way, so the current in the bar is the "
                            "same too"
                        ),
                        standard=(
                            "About the same: the load is a megawatt "
                            "either way, so the busbar current does not "
                            "change"
                        ),
                        expert=(
                            "Unchanged; same load"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "About fifteen times as much. The 800 volt "
                            "bar carries 1,250 amps, and at 54 volts the "
                            "same megawatt needs about 18,519 amps"
                        ),
                        standard=(
                            "About fifteen times as much: 1,250 amps at "
                            "800 volts against about 18,519 amps at 54"
                        ),
                        expert=(
                            "About 15 times: 1,250 A against 18,519 A"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Sixty-four times as much, the same number "
                            "the converter beside the chips divides the "
                            "voltage by"
                        ),
                        standard=(
                            "Sixty-four times as much, the ratio of the "
                            "converter beside the chips"
                        ),
                        expert=(
                            "64 times, the converter ratio"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Current is power divided by voltage. One "
                        "megawatt at 800 volts is 1,250 amps. The same "
                        "megawatt at 54 volts is about 18,519 amps, which "
                        "is 800 divided by 54 times as much, close to "
                        "fifteen. More current needs more copper in the "
                        "same proportion. In this twin's example sizing, "
                        "the 800 volt bar is about 15 kilograms of copper "
                        "and the 54 volt bar about 221. The 64 belongs to "
                        "the converter beside the chips, which works from "
                        "800 volts down to 12."
                    ),
                    standard=(
                        "Current is power over voltage. At 800 volts a "
                        "megawatt is 1,250 amps. The same megawatt at 54 "
                        "volts is about 18,519 amps, 800 over 54 times as "
                        "much. At the same current density the copper "
                        "scales with it: in this twin's illustrative "
                        "sizing, about 15 kilograms against about 221."
                    ),
                    expert=(
                        "I = P/V: 1,250 A at 800 V, about 18,519 A at 54 "
                        "V, 800/54 times. Copper scales: about 15 kg "
                        "against about 221 kg (illustrative)."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The same megawatt, fewer amps",
            script=L(
                novice=(
                    "Now the rack is at full power: a million watts. "
                    "Power is voltage times current. At 800 volts, a "
                    "million watts is 1,250 amps. At 54 volts, the "
                    "voltage racks use today, the same million watts is "
                    "about 18,519 amps. That is nearly fifteen times the "
                    "current, and it needs nearly fifteen times the "
                    "copper. The thin line is this design's copper bar. "
                    "The wide dashed bar beside it is what 54 volts "
                    "would need, drawn at its true relative width: about "
                    "221 kilograms of copper in this model, against "
                    "about 15."
                ),
                standard=(
                    "Full load: one megawatt on the busbar. Current is "
                    "power over voltage. At 800 volts that is 1,250 "
                    "amps. The same megawatt at 54 volts is about 18,519 "
                    "amps, 800 over 54 times as much. At the same "
                    "current density the copper scales with it: the thin "
                    "bar is the real busbar, and the dashed bar beside "
                    "it is the 54 volt one, drawn to that ratio. In this "
                    "twin's illustrative sizing that is about 15 "
                    "kilograms against about 221. NVIDIA's own figure "
                    "for 54 volts is up to 200 kilograms per megawatt "
                    "rack."
                ),
                expert=(
                    "1 MW: 1,250 A at 800 V, 18,519 A at 54 V. Copper "
                    "scales 800/54 at equal current density: ~15 vs ~221 "
                    "kg here; NVIDIA claims up to 200 kg at 54 V."
                ),
            ),
            camera=frame("rack-feed", "rack-busbar", "ghost-busbar", pad=2.0),
            region_ids=["rack-feed", "rack-busbar", "ghost-busbar"],
            layer_reveal=_LOAD,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-ledger-closes",
            title="Both ledgers close",
            script=L(
                novice=(
                    "Step back and add it up. Every stage on the path "
                    "loses a little power as heat. What reaches the "
                    "chips, plus what every stage lost, equals what came "
                    "from the grid, to the watt. That is true for this "
                    "design and for the 54 volt one. This design has "
                    "three conversions on the way and the other has "
                    "five, so it wastes less. NVIDIA claims up to 5 "
                    "percent better efficiency. The loss figures in this "
                    "model were chosen to fit that claim, so they "
                    "illustrate it and do not prove it. And this is "
                    "still an announced design, not one in everyday use."
                ),
                standard=(
                    "At steady full load both ledgers close exactly: "
                    "grid power equals delivered power plus the sum of "
                    "every stage's loss, in whole watts. Three "
                    "conversions here against five in the 54 volt path, "
                    "and no AC-to-DC conversion in the rack against one. "
                    "With this twin's illustrative efficiencies the gap "
                    "is about four points, inside NVIDIA's claim of up "
                    "to 5 percent, which it illustrates and does not "
                    "test. Announced, with Kyber dated 2027 by NVIDIA "
                    "and 2028 by reports."
                ),
                expert=(
                    "Ledgers close exactly. 3 vs 5 conversions; in-rack "
                    "AC/DC 0 vs 1. ~4 points, illustrative, inside "
                    "NVIDIA's 'up to 5%'. Announced."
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
        id="nvidia-800vdc-tour",
        title="One megawatt from the grid to a GPU at 800 V DC",
        intro=L(
            novice=(
                "A guided walk along the path electricity takes to a very "
                "large AI rack, narrated beat by beat. Sit back and watch, "
                "or pause and click anything to look closer; the tour "
                "waits for you."
            ),
            standard=(
                "A narrated walk along the 800 V DC power path as it is "
                "energised. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated power-path walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PathAnatomy) -> TourResponse:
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
