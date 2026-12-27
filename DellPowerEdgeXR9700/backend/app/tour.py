"""The narrated tour of the PowerEdge XR9700: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the sealed box in cross-section, from the shell you
can see from the street, to the coolant loop, to the electronics sealed
inside, pin the trace at the moments that carry the story, and narrate each
one. The frontend player owns the clock; nothing here knows about time, IO
or the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``sealed-against-the-weather``: on a working day the
heat rejected at the outer exchanger equals the power dissipated inside,
and no outside air passes through the enclosure. The beat after it is the
honest cost: on the hottest rated afternoon the weather is the only heat
sink and the margin is nearly gone. Every claim the scripts make is one the
engine, the anatomy or the tests already make; the trace index named in
each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour and not on the anatomy
model, so ``BoxAnatomy`` is unchanged:

    0  what you see from the street: the enclosure, the outer exchanger,
       the cable entries, the mount, and the weather
    1  the coolant loop inside: cold plate and pump
    2  the electronics sealed in: SoC, memory, ports, storage, power
       conversion, iDRAC, heater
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
from .models import HEAT_KINDS, BoxAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "sealed-against-the-weather"

_OUTSIDE = 0
_LOOP = 1
_ELECTRONICS = 2

_HOST = ["soc", "memory", "storage", "fronthaul", "power-conv", "idrac"]
_WAY_OUT = ["coldplate", "pump", "exchanger", "outside-air"]


def layer_map(anatomy: BoxAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"coldplate", "pump"}:
            layers[region.id] = _LOOP
        elif region.kind in HEAT_KINDS:
            layers[region.id] = _ELECTRONICS
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: BoxAnatomy) -> Tour:
    """The XR9700 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-box-with-no-way-in",
            title="A box with no way in",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XR9700, a computer built to "
                    "live outdoors on a pole beside a mobile phone mast. We "
                    "have sliced it open to look inside. The big rectangle "
                    "is its case, and the thing to notice is what the case "
                    "does not have: no vents, no fan, no filter, no opening "
                    "of any kind for outside air. The pole is on the left "
                    "and the weather is on the right. Right now it is 40 "
                    "below zero and the box has no power. Dell announced "
                    "this machine in February 2026; we could not confirm it "
                    "has shipped, so this is a model of the design."
                ),
                standard=(
                    "This is the Dell PowerEdge XR9700, an outdoor server "
                    "for the cell site, drawn in cross-section: pole on the "
                    "left, weather on the right. Dell describes it as fully "
                    "enclosed, rated IP66, with closed-loop liquid cooling. "
                    "The drawing has no vent, no filter and no fan drawing "
                    "outside air through the enclosure, and the outside air "
                    "does not touch the enclosure anywhere. It is -40 °C "
                    "and the box is dark. Announced February 25, 2026; "
                    "Dell said available in the second half of 2026, and "
                    "this twin could not confirm shipment."
                ),
                expert=(
                    "XR9700 in section: sealed IP66 enclosure, no air path, "
                    "closed loop to an outer exchanger. -40 °C, dark. "
                    "Announced; shipment unconfirmed."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="forty-below",
            title="Forty below, and only the supervisor wakes",
            script=L(
                novice=(
                    "Power arrives through a sealed cable entry at the "
                    "bottom. The main processor stays off. Only a small "
                    "supervising computer called the iDRAC wakes up. It "
                    "reads the temperature, finds everything at 40 below, "
                    "and decides the main chip must wait. Holding the big "
                    "chip back until it is warmer is our model of how such "
                    "a box would behave; Dell has not published the details."
                ),
                standard=(
                    "Site power arrives through a sealed entry, and only "
                    "the iDRAC wakes: the always-on management controller. "
                    "It reads the sensors, finds the board at -40 °C, the "
                    "bottom of Dell's rated range, and holds the host off. "
                    "About ten watts are flowing and, with the pump "
                    "stopped, soaking into cold metal. The temperature gate "
                    "is the twin's reading, not documented Dell behaviour."
                ),
                expert=(
                    "Standby: iDRAC only, host held at -40 °C. Gate is "
                    "modeled."
                ),
            ),
            camera=frame("idrac", "power-conv", "cable-seals", pad=4.0),
            region_ids=["idrac", "power-conv", "cable-seals"],
            layer_reveal=_ELECTRONICS,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="warm-before-work",
            title="Warm before work",
            script=L(
                novice=(
                    "The heater switches on, and for about eighteen "
                    "minutes it warms the frozen electronics up to the "
                    "freezing point of water. The pump stays off the whole "
                    "time. The liquid loop exists to carry heat out to the "
                    "cold air, which is the last thing you want while "
                    "warming up. Here the sealed case helps: no draught "
                    "blows through to steal the warmth. A heater is "
                    "reported for this machine; the timing is our "
                    "illustration."
                ),
                standard=(
                    "The heater module switches on. A trade report says "
                    "the XR9700 has one; this beat is the twin's model of "
                    "its use. About 120 W warms the board, plate and "
                    "coolant from -40 to 0 °C, and the time is arithmetic, "
                    "heat capacity times rise over power: about eighteen "
                    "minutes. The pump stays off, because the loop would "
                    "carry the heater's output straight to the outside "
                    "air. The ledger shows nothing at the exchanger and "
                    "every watt as warming."
                ),
                expert=(
                    "Preheat: ~120 W, pump off, -40 to 0 °C in ~18 min. "
                    "All heat to thermal mass. Modeled."
                ),
            ),
            camera=frame("heater", "coldplate", "idrac", pad=3.0),
            region_ids=["heater", "coldplate", "idrac"],
            layer_reveal=_ELECTRONICS,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-loop-starts",
            title="The loop starts with the processor",
            script=L(
                novice=(
                    "Warm enough. The heater goes off, and the main "
                    "processor and the pump start together. Follow the "
                    "heat: from the chip into the cold plate beneath it, "
                    "along with the liquid to the pump, through the wall "
                    "to the heat exchanger on the outside, and into the "
                    "outside air. From now on, the heat leaving at the "
                    "outside equals the power used inside. The pump is "
                    "barely turning, because on a morning this cold the "
                    "outside air cools far too well."
                ),
                standard=(
                    "At the threshold the heater goes off and the Xeon 6 "
                    "SoC boots. The pump starts with it, and the ledger "
                    "changes: with coolant moving, every watt dissipated "
                    "inside reaches the outer exchanger, so shell heat "
                    "equals inside power exactly. Plate, pump, wall, "
                    "exchanger, air: one line out. In the model the pump "
                    "runs at a tenth of full speed, because an exchanger "
                    "sized for 46 °C is far too effective at -40 °C. The "
                    "pump control is illustrative."
                ),
                expert=(
                    "Host up, heater off, pump at 10%. Shell = inside from "
                    "here. One path: plate, pump, exchanger, air."
                ),
            ),
            camera=frame("soc", *_WAY_OUT),
            region_ids=["soc", *_WAY_OUT],
            layer_reveal=_ELECTRONICS,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="fifteen-sectors",
            title="Fifteen sectors on air",
            script=L(
                novice=(
                    "Now the box does its job. A phone mast has radios at "
                    "the top and a computer that tells them what to send. "
                    "This is that computer. Its network ports connect to "
                    "the radios over fibre, and the mast starts carrying "
                    "calls and data. Each direction an antenna faces is "
                    "called a sector, and Dell says one box can serve up "
                    "to 15. Nobody climbed the pole to set it up: it "
                    "fetched its own settings over the network."
                ),
                standard=(
                    "The Cloud RAN software starts: a base station's "
                    "baseband processing as software on the Xeon, with "
                    "vRAN Boost, the accelerator built into the chip, "
                    "doing the error correction. The fronthaul ports link "
                    "to the radio units and the sectors go on air, up to "
                    "15 per server by Dell's figure, depending on "
                    "configuration. iDRAC's zero-touch provisioning means "
                    "the box configured itself from the network."
                ),
                expert=(
                    "DU stack up on Xeon 6 SoC + vRAN Boost; 15 sectors "
                    "(Dell max); ZTP."
                ),
            ),
            camera=frame("soc", "memory", "fronthaul", "cable-seals"),
            region_ids=["soc", "fronthaul", "cable-seals"],
            layer_reveal=_ELECTRONICS,
            trace_cursor=4,
            duration_ms=24_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "So far the box has only warmed itself up and started. Next it "
                        "does a full day's work, handling phone traffic and AI at the "
                        "same time, and it makes far more heat. What do you think has to "
                        "change at the wall of the box to get that heat out?"
                    ),
                    standard=(
                        "The box goes from a cold start to full radio traffic plus AI "
                        "inference, and far more heat. What changes at the enclosure wall "
                        "to carry it out?"
                    ),
                    expert=(
                        "Cold start to full RAN plus inference: what changes at the wall?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "A flap opens and fans pull outside air across the electronics "
                            "when they get hot"
                        ),
                        standard=(
                            "A vent opens and fans draw outside air across the electronics at "
                            "high load"
                        ),
                        expert=(
                            "Vent opens; forced outside air at load"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Nothing new crosses the wall. The pump runs faster and all the "
                            "heat leaves as warm liquid, with no outside air let in"
                        ),
                        standard=(
                            "Nothing new crosses the wall: the pump speeds up and every watt "
                            "leaves in the coolant, with no outside air inside"
                        ),
                        expert=(
                            "Nothing: pump speeds up, zero outside air"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Nothing can change, so the box slows its work down to stay cool "
                            "enough"
                        ),
                        standard=(
                            "Nothing can change, so the box throttles the workload to stay "
                            "within its limit"
                        ),
                        expert=(
                            "Nothing; the workload is throttled"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "About 385 W of heat is made inside the box. The heat given off "
                        "at the outer heat exchanger is exactly equal to it, and the "
                        "amount of outside air passing through the box is zero. Every "
                        "part is inside the sealed wall, so there is nothing left for "
                        "moving air to carry. Air-cooled outdoor servers need a dust "
                        "filter. This box has no filter because it has no airflow."
                    ),
                    standard=(
                        "About 385 W is dissipated inside the enclosure. The heat "
                        "rejected at the outer exchanger equals it exactly, and the "
                        "outside air through the enclosure is zero: every part is inside "
                        "the sealed wall. The air-cooled XR servers need a dust filter; "
                        "this box deletes the filter by deleting the airflow."
                    ),
                    expert=(
                        "About 385 W inside; exchanger heat equals it exactly; outside "
                        "air through the enclosure is zero. No airflow, so no filter."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Sealed against the weather",
            script=L(
                novice=(
                    "Skip ahead to an ordinary spring day. The box is "
                    "busy, using nearly 400 watts, and all of it turns "
                    "into heat. This is the whole idea of the machine, so "
                    "look at two counters. Heat leaving at the outside "
                    "surface equals the power used inside, exactly. "
                    "Outside air passing through the box: zero. Roadside "
                    "dust, rain and salt are all carried by that air, and "
                    "none of it gets in, because the air never gets in. "
                    "Heat crosses the wall as warm liquid in a pipe. Air "
                    "does not cross it at all."
                ),
                standard=(
                    "A mild working day: full radio traffic plus AI "
                    "inference, about 385 W dissipated inside the "
                    "enclosure. This is the step the twin exists for. The "
                    "heat rejected at the outer exchanger equals the "
                    "power dissipated inside, exactly, and the outside "
                    "air through the enclosure is zero. The engine routes "
                    "each part's heat by where the map draws it, and "
                    "every part is inside the sealed wall. The air-cooled "
                    "XR servers in this repo's PhysicsXR app need a dust "
                    "filter; this box deletes the filter by deleting the "
                    "airflow."
                ),
                expert=(
                    "~385 W: shell = inside exactly; zero outside air "
                    "through the enclosure. Routed by the map."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["enclosure", *_HOST, *_WAY_OUT],
            layer_reveal=_ELECTRONICS,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-weather-is-the-only-sink",
            title="The weather is the only heat sink",
            script=L(
                novice=(
                    "Now the worst afternoon of summer: 46 °C, in full "
                    "sun. This is the price of sealing the box. Heat only "
                    "flows from hotter things to cooler things, and the "
                    "only places this box can send its heat are the hot "
                    "air around it and the sky. So the liquid has to be "
                    "hotter than the air, and the chip hotter than the "
                    "liquid. The pump is flat out. For a grey box in a "
                    "light breeze the chip is about seven degrees from "
                    "its limit, and the sunshine alone took about three "
                    "more; in still air it would be over. Nothing "
                    "has got in. The 46 °C rating is Dell's; the "
                    "temperatures inside are our estimate."
                ),
                standard=(
                    "The top of Dell's rated range: 46 °C with sun on the "
                    "shell, the longest stage in the trace. The weather "
                    "is the only heat sink, so the temperatures stack on "
                    "top of the day: the shell above the air, then the "
                    "coolant, then the silicon. For a mid-gray box in a "
                    "1 m/s breeze the model puts the silicon about 7 °C "
                    "under its limit with the pump at 100%; the sun alone "
                    "takes about 3 °C of what was left. Still air "
                    "would cost more than the sunlight does and put it "
                    "over. These are clear-sky estimates; the rating is "
                    "Dell's."
                ),
                expert=(
                    "46 °C + sun, pump 100%, ~7 °C headroom at 1 m/s; over "
                    "the limit in still air. Clear-sky estimate."
                ),
            ),
            camera=frame("soc", *_WAY_OUT),
            region_ids=["soc", *_WAY_OUT],
            layer_reveal=_ELECTRONICS,
            trace_cursor=6,
            duration_ms=30_000,
        ),
        TourStep(
            # DCI-240: the seconds are the hot step's pumpStopSeconds.
            id="if-the-pump-stopped",
            title="If the pump stopped now",
            script=L(
                novice=(
                    "Suppose the pump stopped right now, on this hottest "
                    "afternoon. There is no fan to take over, so the heat "
                    "would stay beside the chip. By our estimate the chip "
                    "would reach its limit in somewhere between 16 and 78 "
                    "seconds, depending on how much of the still liquid "
                    "helps soak up the heat. This evening the same box "
                    "would have between about 40 seconds and 4 minutes. "
                    "The chip's own protection would slow it down in "
                    "time. Dell does not say what the box does when its "
                    "pump fails, and the heat figures behind these times "
                    "are our assumptions."
                ),
                standard=(
                    "If the loop stopped now there would be no fan to fall "
                    "back on. The model puts the silicon at its limit in "
                    "16 to 78 seconds, the range set by how much of the "
                    "still coolant warms with the plate. This evening it "
                    "would take 39 to 255 seconds. The processor's own "
                    "throttle holds the limit; a controller can only shed "
                    "sectors in good order before that. Both heat "
                    "capacities behind the range are assumptions, and "
                    "Dell publishes nothing about pump redundancy."
                ),
                expert=(
                    "Loop stopped: limit in 16 to 78 s here, 39 to 255 s "
                    "this evening (assumed 400 to 3,600 J/K). The throttle "
                    "holds it."
                ),
            ),
            camera=frame("soc", *_WAY_OUT),
            region_ids=["soc", "coldplate", "pump"],
            layer_reveal=_ELECTRONICS,
            trace_cursor=6,
            duration_ms=30_000,
        ),
        TourStep(
            id="evening",
            title="Evening, and the margin comes back",
            script=L(
                novice=(
                    "The sun sets and the air cools to 30 °C. Nothing "
                    "inside the box has changed, yet the chip is now 26 "
                    "degrees below its limit instead of 7. What squeezed "
                    "it this afternoon was the weather, not the work. "
                    "That is the trade this machine makes: it is tied to "
                    "the day outside, and in return, from a frozen "
                    "morning to a scorching afternoon, no outside air "
                    "ever passed through it. We could not confirm that "
                    "the XR9700 has shipped; this is a model of the "
                    "design."
                ),
                standard=(
                    "Evening: 30 °C, no sun, the same load and the same "
                    "pump speed, and the margin is back to about 26 °C. "
                    "Every degree of that came from outside the box. A "
                    "sealed server's thermal margin belongs to the "
                    "weather as much as to the hardware; what the seal "
                    "buys is that outside air through the enclosure was "
                    "zero on every step, from -40 to 46 °C. Announced "
                    "February 2026; shipment not confirmed by this twin."
                ),
                expert=(
                    "30 °C, same load: ~26 °C headroom. Margin tracks the "
                    "sink; zero outside air throughout. Shipment "
                    "unconfirmed."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="xr9700-tour",
        title="Inside a sealed XR9700, from a frozen start to a hot afternoon",
        intro=L(
            novice=(
                "A guided walk through a sealed outdoor computer, from a "
                "morning at 40 below to the hottest afternoon it is built "
                "for, narrated beat by beat. Sit back and watch, or pause "
                "and click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the sealed box, from a -40 °C "
                "start to a 46 °C afternoon. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated thermal walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: BoxAnatomy) -> TourResponse:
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
