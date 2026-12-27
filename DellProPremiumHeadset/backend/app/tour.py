"""The narrated tour of the WL7024 headset twin: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one charge across the map and through a working day, from
Dell's 750 mAh and four run times, through music and a call, to fifteen
minutes on the dock. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``the-call-costs-more-than-the-quiet``: the same hour
that took 12.5 mAh as music takes 28.8 mAh as a call, and noise cancelling
added only about 3. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. The peel goes from the outside in:

    0  what sits outside the headset: dock, cable, receiver, hosts
    1  the pack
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
SIGNATURE_STEP_ID = "the-call-costs-more-than-the-quiet"

_OUTSIDE = 0
_PACK = 1
_LOADS = 2


def layer_map(anatomy: HeadsetAnatomy) -> dict[str, int]:
    """Region id -> layer, from each region's zone, so a new region lands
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
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-battery-two-promises",
            title="One battery, 80 hours or 26",
            script=L(
                novice=(
                    "This is a map of Dell's office headset, the Pro "
                    "Premium Wireless ANC Headset. It is not a picture of "
                    "the product. It is a diagram of where its electric "
                    "charge comes from and where it goes. Charge comes in "
                    "on the left, from a dock or a cable. The battery is "
                    "in the middle. The parts that use the charge are on "
                    "the right. Dell's page says the battery lasts up to "
                    "80 hours. It also says up to 26 hours. Both are true. "
                    "This tour follows one working day to show why."
                ),
                standard=(
                    "This is the Dell Pro Premium Wireless ANC Headset, "
                    "drawn as a path for charge: the dock and cable on "
                    "the left, the pack in the middle, the blocks that "
                    "draw from it on the right. Dell's page gives this "
                    "one pack four run times, from 80 hours down to 26. "
                    "The tour follows one working day to show what the "
                    "difference is spent on."
                ),
                expert=(
                    "WL7024 as a charge path: dock, pack, loads. One "
                    "pack, run times from 80 h to 26 h. One day shows why."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="seven-fifty-over-the-hours",
            title="750 mAh, divided by the hours",
            script=L(
                novice=(
                    "Start with the battery. Dell says it holds 750 mAh. "
                    "That is a measure of electric charge, a little like "
                    "litres in a tank. Dell also gives four run times. "
                    "Listening lasts up to 80 hours with noise cancelling "
                    "off, and 60 with it on. Calls last up to 28 hours "
                    "with it off, and 26 with it on. If a tank empties in "
                    "80 hours, you know how fast it drains. Divide 750 by "
                    "each run time and you get four rates: about 9.4, "
                    "12.5, 26.8 and 28.8 milliamps. The battery size and "
                    "the hours are Dell's. The division is all the twin "
                    "adds."
                ),
                standard=(
                    "The pack holds 750 mAh, by Dell's figure. Dell gives "
                    "four run times with the busy light off: listening 80 "
                    "hours with ANC off and 60 with it on, talk 28 hours "
                    "and 26. A capacity and a run time are an average "
                    "current. Divided out, the four are about 9.4, 12.5, "
                    "26.8 and 28.8 milliamps. Nothing is assumed in "
                    "those: they are Dell's figures, one over another."
                ),
                expert=(
                    "750 mAh over 80, 60, 28 and 26 hours: 9.4, 12.5, "
                    "26.8 and 28.8 mA. Derived, nothing assumed."
                ),
            ),
            camera=frame("pack", pad=8.0),
            region_ids=["pack"],
            layer_reveal=_PACK,
            trace_cursor=0,
            duration_ms=30_000,
        ),
        TourStep(
            id="what-quiet-costs",
            title="What the quiet costs",
            script=L(
                novice=(
                    "The day begins with an hour of music, noise "
                    "cancelling on. Dell's 60 hours means this hour takes "
                    "12.5 mAh. With noise cancelling off it would have "
                    "taken about 9.4. So the quiet costs about 3.1 mAh an "
                    "hour. That pays for the small microphones that "
                    "listen to the room, and the electronics that play "
                    "the opposite sound into your ears. It is a modest "
                    "price. After the hour, the battery holds 737.5 of "
                    "its 750."
                ),
                standard=(
                    "An hour of music with ANC on takes 12.5 mAh, from "
                    "Dell's 60 hours. With ANC off the same hour would "
                    "take about 9.4. The difference, about 3.1 milliamps, "
                    "is the price of noise cancelling while listening. "
                    "The pack holds 737.5 mAh."
                ),
                expert="1 h listening, ANC on: 12.5 mAh. ANC costs 3.1 mA. 737.5 left.",
            ),
            camera=frame("pack", "speakers", "anc"),
            region_ids=["pack", "speakers", "anc"],
            layer_reveal=_LOADS,
            trace_cursor=1,
            duration_ms=26_000,
            # Spec 29: asked after this beat is narrated; the signature beat
            # that follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Dell says 80 hours and 26 hours for the same "
                        "battery. What is the headset doing in the other "
                        "54 hours' worth of charge?"
                    ),
                    standard=(
                        "Dell says 80 hours and 26 hours for the same "
                        "battery. What is the headset doing in the other "
                        "54?"
                    ),
                    expert="80 h and 26 h, one pack. Where do the other 54 go?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Cancelling noise: that is the big drain, and "
                            "the 26 hours has it switched on"
                        ),
                        standard="Mostly cancelling noise",
                        expert="ANC",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Being on a call: sending your voice and "
                            "running the microphones costs far more than "
                            "noise cancelling does"
                        ),
                        standard="Mostly being on a call: the voice going out costs far more than noise cancelling",
                        expert="The call: about 16 mA against 3 for ANC",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Nothing different: the battery simply holds "
                            "less charge when you are on a call"
                        ),
                        standard="Nothing: the pack holds less on a call",
                        expert="Nothing; less capacity",
                    )),
                ],
                explanation=L(
                    novice=(
                        "It is the call. The battery holds the same 750 "
                        "mAh whatever you do. Noise cancelling adds about "
                        "3 milliamps. Being on a call adds about 16 to 17 "
                        "more than music, because the headset is sending "
                        "your voice, running its microphones and cleaning "
                        "up what they hear. Those figures are Dell's run "
                        "times divided and subtracted. Dell does not say "
                        "how the call's extra is shared out."
                    ),
                    standard=(
                        "The call. The pack is 750 mAh in every mode. "
                        "Dell's run times put ANC at about 3 mA and a "
                        "call at about 16 to 17 mA over listening: the "
                        "uplink, the microphones and the noise reduction "
                        "together. Dell publishes no split between them."
                    ),
                    expert=(
                        "The call: 16 to 17 mA over listening, against "
                        "3 mA for ANC. Split not published."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A one-hour call takes 28.8 mAh where music took 12.5",
            script=L(
                novice=(
                    "At nine o'clock a call starts, and it lasts an hour. "
                    "The battery is the same. The headset is doing more. "
                    "It sends your voice as well as receiving sound. Its "
                    "seven microphones are working. And it cleans the "
                    "noise out of what they pick up. Dell says calls last "
                    "26 hours with noise cancelling on. So this hour "
                    "takes 750 divided by 26, about 28.8 mAh. The hour of "
                    "music took 12.5. The call costs about 16 more, for "
                    "the same hour. That is five times what noise "
                    "cancelling added. So the 54 hours between Dell's two "
                    "figures are spent on calls, and very little on "
                    "quiet. Dell does not say how the extra divides "
                    "between the radio, the microphones and the "
                    "processing, and the twin does not guess."
                ),
                standard=(
                    "The nine o'clock call runs an hour with ANC on. "
                    "Dell's 26 hours of talk is 28.8 milliamps, so the "
                    "hour takes 28.8 mAh, where the hour of music took "
                    "12.5. Being on a call costs about 16 milliamps more, "
                    "and about 17 with ANC off. Noise cancelling cost "
                    "about 3. The gap between Dell's 80 hours and its 26 "
                    "is the call: the uplink, the seven microphones and "
                    "the noise reduction on your voice. Dell publishes no "
                    "split between them, and the twin draws none."
                ),
                expert=(
                    "1 h talk, ANC on: 28.8 mAh against 12.5 listening. "
                    "Call adds 16 to 17 mA; ANC adds 3. Split not "
                    "published."
                ),
            ),
            camera=frame("pack", "controller", "speakers", "anc", "mics"),
            region_ids=["pack", "controller", "anc", "mics"],
            layer_reveal=_LOADS,
            trace_cursor=2,
            duration_ms=38_000,
        ),
        TourStep(
            id="within-rounding",
            title="Is ANC cheaper on a call? Within rounding, no",
            script=L(
                novice=(
                    "Here is a trap in the numbers. On a call, Dell's "
                    "figures put noise cancelling at about 2.1 milliamps. "
                    "While listening, it was 3.1. It looks as if noise "
                    "cancelling is cheaper on a call. The twin does not "
                    "say so. Dell's run times are whole hours. A figure "
                    "given as 26 hours could be a little more or a little "
                    "less. Allow half an hour each way, and the cost on a "
                    "call could be anywhere from about 1.0 to 3.1. That "
                    "overlaps the listening figure. So the two agree, "
                    "within rounding. Reading the hours that way is the "
                    "twin's choice. Dell does not say how it rounds."
                ),
                standard=(
                    "During a call Dell's two talk times put ANC at about "
                    "2.1 milliamps, against 3.1 while listening. The twin "
                    "does not read that as ANC being cheaper on calls. "
                    "The run times are whole hours. Read as rounded to "
                    "the nearest hour, which is the twin's reading, the "
                    "cost on a call lies between about 1.0 and 3.1 "
                    "milliamps. That overlaps the listening range, so the "
                    "figures are consistent within rounding."
                ),
                expert=(
                    "ANC on calls: 2.1 mA, range 1.0 to 3.1 with hours "
                    "rounded to the nearest (assumed). Overlaps 3.0 to "
                    "3.3 listening. No claim."
                ),
            ),
            camera=frame("anc", "mics", pad=4.0),
            region_ids=["anc", "mics"],
            layer_reveal=_LOADS,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-day-is-a-fifth",
            title="Eight hours worn: 165.4 mAh",
            script=L(
                novice=(
                    "At five o'clock the headset has been worn for eight "
                    "hours. Four were calls and four were music, all with "
                    "noise cancelling on. The day used about 165 mAh. "
                    "That is a little over a fifth of the battery. The "
                    "calls took seven tenths of it, though they were only "
                    "half the hours. At this rate, one charge lasts about "
                    "four and a half working days. The twin made this day "
                    "up, so that figure is an estimate. The rates behind "
                    "it are Dell's run times."
                ),
                standard=(
                    "By 17:00 the headset has been worn eight hours: four "
                    "on calls and four on music, ANC on. The day took "
                    "165.4 mAh, 22 percent of the pack, and 70 percent of "
                    "that went on the calls. On this day a charge lasts "
                    "about four and a half days. The currents are Dell's "
                    "figures divided. The day is the twin's assumption, "
                    "so the result is an estimate."
                ),
                expert=(
                    "8 h, 4 talk and 4 listening: 165.4 mAh, 4.5 days "
                    "per charge. Estimate: the day is assumed."
                ),
            ),
            camera=frame("pack", pad=8.0),
            region_ids=["pack"],
            layer_reveal=_LOADS,
            trace_cursor=8,
            duration_ms=28_000,
        ),
        TourStep(
            id="fifteen-minutes-on-the-dock",
            title="Fifteen minutes on the dock: 112.5 mAh back",
            script=L(
                novice=(
                    "Before going home, the headset sits on its dock for "
                    "fifteen minutes. Dell says that gives 12 hours of "
                    "listening. Its footnote says noise cancelling and "
                    "the busy light are off for that figure. Listening "
                    "like that uses about 9.4 mAh an hour. So 12 hours is "
                    "112.5 mAh. That is two thirds of what the whole day "
                    "used. To do it, the dock must charge at 450 "
                    "milliamps on average. Dell gives the charging power "
                    "as 2.5 watts. If the battery is 3.7 volts, which is "
                    "the twin's assumption and not Dell's figure, about "
                    "two thirds of that power reaches the cell. That is "
                    "believable. So Dell's five figures agree with one "
                    "another."
                ),
                standard=(
                    "Fifteen minutes on the dock. Dell says that gives 12 "
                    "hours of listening, and the footnote names the mode: "
                    "busy light and ANC off. Twelve hours at 9.4 "
                    "milliamps is 112.5 mAh, 68 percent of what the day "
                    "used, put back at an average of 450 milliamps. "
                    "Against Dell's 2.5 watts of charging power, and at "
                    "an assumed 3.7 volts, about 67 percent reaches the "
                    "cell. The voltage is the twin's estimate. The fifth "
                    "figure agrees with the other four."
                ),
                expert=(
                    "Dock 15 min: 12 h at 9.4 mA is 112.5 mAh, 450 mA "
                    "mean. 67 % of 2.5 W at an assumed 3.7 V."
                ),
            ),
            camera=frame("dock", "pack"),
            region_ids=["dock", "pack"],
            layer_reveal=_LOADS,
            trace_cursor=9,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-ledger-closes",
            title="The ledger closes",
            script=L(
                novice=(
                    "The day ends with an hour of music on the way home, "
                    "noise cancelling off. Now add it all up. The battery "
                    "started with 750, and the dock added 112.5. That "
                    "makes 862.5. Music took about 59, calls took about "
                    "115, and about 688 are still in the battery. That "
                    "also makes 862.5. The twin counted the charge two "
                    "ways all day, and the two counts never differed. A "
                    "battery and its run times are one ledger. Dell's "
                    "numbers close."
                ),
                standard=(
                    "The last hour is music with ANC off, the 80-hour "
                    "mode. Then the ledger. In: 750 mAh at 08:00 and "
                    "112.5 from the dock, 862.5. Out and held: 59.4 on "
                    "listening, 115.4 on calls, 687.7 in the pack, 862.5. "
                    "The gap between the two counts was zero on every "
                    "step. The capacity, the hours and the fast charge "
                    "are Dell's. The day is the twin's."
                ),
                expert="862.5 mAh in, 59.4 + 115.4 + 687.7 out and held. Gap 0 on every step.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="wl7024-tour",
        title="One charge, one day",
        intro=L(
            novice=(
                "A short guided walk through one working day on one "
                "battery charge. You can pause at any point and explore "
                "the map yourself; pressing play puts the view back."
            ),
            standard=(
                "A narrated walk through one charge and one working day. "
                "Pause to explore the map; resuming restores the framing."
            ),
            expert="Narrated day trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: HeadsetAnatomy) -> TourResponse:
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
