"""The narrated tour of the Dell Pro 5 Wireless Speakerphone (SL525): pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that follow one meeting across the map, from a charged puck through pairing
to four people who are all in range and none close enough, the far end's
echo, double-talk, the puck moved to the middle of the table and the
battery at the end of the day. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``the-room-sets-the-reach``: four seats inside Dell's
2.5 m pickup range, none inside the room's critical distance. Every claim
the scripts make is one the engine, the anatomy or ``tests/test_engine.py``
already makes; each beat's ``trace_cursor`` is the step whose description
says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. The peel goes from the outside in:

    0  the desk and the far end
    1  the puck's electronics: radio and battery
    2  the acoustic path: room, microphones, speaker, echo canceller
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
from .models import PuckAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-room-sets-the-reach"

_OUTSIDE = 0
_ELECTRONICS = 1
_ACOUSTIC = 2

_ACOUSTIC_IDS = ("talkers", "walls", "mics", "speaker", "aec")
_ELECTRONICS_IDS = ("controller", "battery")


def layer_map(anatomy: PuckAnatomy) -> dict[str, int]:
    """Every region's layer. A region not named here is outside the puck."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.id in _ACOUSTIC_IDS:
            layers[region.id] = _ACOUSTIC
        elif region.id in _ELECTRONICS_IDS:
            layers[region.id] = _ELECTRONICS
        else:
            layers[region.id] = _OUTSIDE
    return layers


#: No photographs: none of the product is licensed for this repo.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: PuckAnatomy) -> Tour:
    """The speakerphone tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-puck-drawn-with-its-room",
            title="A puck drawn with its room",
            script=L(
                novice=(
                    "This is a map of a speakerphone, drawn as blocks. It "
                    "is not a picture of the product. A speakerphone is a "
                    "round puck that sits on a table so a whole room can "
                    "join a call. On the left of the map is the room: the "
                    "people talking, and the walls and ceiling. In the "
                    "middle is the puck, with its four microphones, its "
                    "loudspeaker and its battery. On the right are the "
                    "laptop and phone it connects to, and the people at "
                    "the far end of the call. The room takes up as much of "
                    "the map as the device because, as you will see, the "
                    "room decides how well the device can hear. Right now "
                    "the puck is charged. Dell says a full charge lasts 12 "
                    "hours of calls."
                ),
                standard=(
                    "The Dell Pro 5 Wireless Speakerphone, SL525, as a "
                    "block diagram of where sound goes. The room is on the "
                    "left, talkers above and walls below. The puck is in "
                    "the middle: four microphones, one 60 mm speaker, the "
                    "echo canceller, the radio and the battery. The desk "
                    "and the far end are on the right. It starts charged, "
                    "and Dell gives 12 hours in talk mode."
                ),
                expert="SL525 block map: room, puck, desk, far end. Charged; 12 h talk (Dell).",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=30_000,
        ),
        TourStep(
            id="two-links-at-once",
            title="Two links at once",
            script=L(
                novice=(
                    "Before a call the puck has to be joined to something. "
                    "Here it is joined to two things. A small plug from "
                    "the box, which Dell calls a wireless audio receiver, "
                    "sits in the laptop and talks to the puck by radio. A "
                    "phone is joined over Bluetooth. Dell says the puck "
                    "remembers up to eight devices and can be connected to "
                    "two of them at once, so both of its live connections "
                    "are now in use."
                ),
                standard=(
                    "Pairing. The laptop reaches the puck through the "
                    "in-box USB-C wireless audio receiver and a phone "
                    "through Bluetooth 5.3. Dell's limits are 8 paired "
                    "devices and 2 simultaneous connections, and this is "
                    "two of two."
                ),
                expert="Receiver + Bluetooth 5.3: 2 of 8 paired, 2 of 2 connected (Dell).",
            ),
            camera=frame("controller", "receiver", "laptop", "phone"),
            region_ids=["controller", "receiver", "laptop", "phone"],
            layer_reveal=_OUTSIDE,
            trace_cursor=1,
            duration_ms=24_000,
            # Spec 29: asked after this beat is narrated; the signature beat
            # that follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Dell says the microphones pick up voices up to "
                        "2.5 metres away. Someone sits 2.5 metres from "
                        "the puck in an ordinary meeting room with hard "
                        "walls. What do the microphones mostly hear of "
                        "that person?"
                    ),
                    standard=(
                        "Dell lists a 2.5 m pickup range. For a talker at "
                        "2.5 m in an untreated meeting room, what "
                        "dominates at the microphones?"
                    ),
                    expert="Talker at 2.5 m, untreated room. What dominates?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Their voice arriving directly, because 2.5 "
                            "metres is inside the range Dell states"
                        ),
                        standard="The direct sound: 2.5 m is inside the stated range",
                        expert="Direct sound",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The room's echo of their voice: the sound "
                            "that bounced off the walls first is louder "
                            "than the sound that came straight"
                        ),
                        standard="The room's echo of their voice, louder than the direct sound",
                        expert="Reverberant sound",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Nothing at all: past about half a metre the "
                            "microphones cannot hear a voice"
                        ),
                        standard="Nothing: the voice is out of reach past half a metre",
                        expert="Nothing",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The person is in range, and their words do get "
                        "through. But the part of their voice that comes "
                        "straight to the puck fades with distance, while "
                        "the part that bounces around the room is about "
                        "as loud everywhere. In the twin's estimate of an "
                        "ordinary 6 by 4 metre room the two are equal at "
                        "about 0.59 metres, and at 2.5 metres the direct "
                        "part is nearly 13 decibels below the echo. The "
                        "2.5 metres is Dell's figure. The room and the "
                        "decibels are the twin's estimate."
                    ),
                    standard=(
                        "In range, and mostly reverberant. In the twin's "
                        "estimate of a 6 x 4 x 2.7 m room at 0.7 s the "
                        "critical distance is about 0.59 m, and at 2.5 m "
                        "the direct sound is 12.6 dB below the "
                        "reverberant field. The range is Dell's; the room "
                        "figures are the twin's estimate."
                    ),
                    expert="d_c 0.59 m (twin's estimate); DRR -12.6 dB at 2.5 m. Range is Dell's.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Four people sit down: all in range, none close enough",
            script=L(
                novice=(
                    "Four people sit down, 0.6, 1.0, 1.5 and 2.5 metres "
                    "from the puck. All four are inside the 2.5 metres "
                    "Dell states, so the first count reads 4 of 4. Now "
                    "look at the two lines into the microphones. One "
                    "comes from the talkers: their voices, arriving "
                    "directly. The other comes from the walls: the same "
                    "voices after bouncing around the room. The direct "
                    "line gets weaker with distance. The wall line does "
                    "not. In this room, by the twin's estimate, they are "
                    "equal at about 0.59 metres from the puck, and all "
                    "four people sit farther away than that. So the "
                    "second count reads 0 of 4. The room is the twin's "
                    "invention, an ordinary 6 by 4 metre meeting room "
                    "with hard surfaces. The reach of this speakerphone "
                    "is set by the room it is put in, not by the device."
                ),
                standard=(
                    "Four talkers at 0.6, 1.0, 1.5 and 2.5 m. Inside "
                    "Dell's 2.5 m pickup range: 4 of 4. Inside the room's "
                    "critical distance: 0 of 4. Two paths reach the "
                    "microphones, the direct one from the talkers and the "
                    "reverberant one from the walls, and in an assumed "
                    "6 x 4 x 2.7 m room at 0.7 s they are equal at about "
                    "0.59 m. At 2.5 m the direct sound is 12.6 dB below "
                    "the room. The range is Dell's; the room and the "
                    "decibels are the twin's estimates. The room sets the "
                    "reach, not the device."
                ),
                expert=(
                    "In range 4/4 (Dell's 2.5 m); inside d_c 0/4 (0.59 m, "
                    "twin's estimate). DRR -12.6 dB at 2.5 m."
                ),
            ),
            camera=frame("talkers", "walls", "mics"),
            region_ids=["talkers", "walls", "mics"],
            layer_reveal=_ACOUSTIC,
            trace_cursor=2,
            duration_ms=40_000,
        ),
        TourStep(
            id="the-far-end-hears-itself",
            title="The far end talks, and the room answers",
            script=L(
                novice=(
                    "Now the far end speaks. Their voice comes out of the "
                    "loudspeaker, goes around the room, and comes back "
                    "into the microphones right beside it. An echo "
                    "canceller is there to take it out again so they do "
                    "not hear themselves. It can only take out the echo "
                    "that arrives within the short time it keeps track "
                    "of. Dell does not say how long that is, so the twin "
                    "assumes 128 thousandths of a second. This room rings "
                    "for 0.7 seconds, and the echo that arrives too late "
                    "to be cancelled is, by the twin's estimate, only 11 "
                    "decibels quieter than the whole."
                ),
                standard=(
                    "The far end talks. The speaker's output returns from "
                    "the walls into the microphones, and the echo "
                    "canceller removes the part its filter spans. Dell "
                    "publishes no filter length; with an assumed 128 ms "
                    "the echo outside the filter is about 11.0 dB down in "
                    "this room, and with 256 ms about 21.9 dB down. Both "
                    "are the twin's estimates."
                ),
                expert="Residual echo -11.0 dB at 128 ms, -21.9 dB at 256 ms (assumed tails).",
            ),
            camera=frame("walls", "mics", "speaker", "aec"),
            region_ids=["walls", "mics", "speaker", "aec"],
            layer_reveal=_ACOUSTIC,
            trace_cursor=3,
            duration_ms=32_000,
        ),
        TourStep(
            id="talking-over-each-other",
            title="Both ends talk at once",
            script=L(
                novice=(
                    "Someone in the room answers before the far end has "
                    "finished. The leftover echo is still there, and the "
                    "simplest way to hide it is to turn the microphones "
                    "down for a moment, which also hides the first part "
                    "of the answer. The twin estimates each such moment "
                    "at about 222 thousandths of a second in this room, "
                    "and over six interruptions about 1.3 seconds of "
                    "speech is clipped. Dell says the product is full "
                    "duplex and gives no figure; the count and the rule "
                    "are the twin's assumptions."
                ),
                standard=(
                    "Double-talk. Echo the canceller could not remove is "
                    "suppressed, and the near talker is suppressed with "
                    "it. On the twin's rule the hold after each "
                    "interruption is 222 ms here, and six interruptions "
                    "clip 1,332 ms. Dell lists full-duplex audio with no "
                    "figures; every input to this sum is assumed."
                ),
                expert="Hold 222 ms x 6 = 1,332 ms clipped. All assumed.",
            ),
            camera=frame("talkers", "mics", "speaker", "aec"),
            region_ids=["talkers", "mics", "speaker", "aec"],
            layer_reveal=_ACOUSTIC,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="move-the-puck",
            title="The puck moves to the middle of the table",
            script=L(
                novice=(
                    "Somebody slides the puck to the middle of the table. "
                    "The person who was 2.5 metres away is now 1.5 metres "
                    "away, and by the twin's estimate their voice arrives "
                    "about 4 decibels stronger against the room's echo "
                    "than before. That "
                    "cost nothing. But the count of people close enough "
                    "to be heard mostly directly is still 0 of 4, because "
                    "the half metre belongs to the room, and the room has "
                    "not changed."
                ),
                standard=(
                    "The puck goes to the middle of the table. The worst "
                    "seat drops from 2.5 m to 1.5 m and its "
                    "direct-to-reverberant ratio rises from -12.6 to "
                    "-8.1 dB, by the twin's estimate. Seats inside the "
                    "critical distance: still 0 of 4. Placement moves the "
                    "seats; only the room moves the critical distance."
                ),
                expert="Worst seat 2.5 to 1.5 m: -12.6 to -8.1 dB (estimate). Inside d_c still 0/4.",
            ),
            camera=frame("talkers", "mics"),
            region_ids=["talkers", "mics"],
            layer_reveal=_ACOUSTIC,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-day-on-half-a-charge",
            title="A day on half a charge",
            script=L(
                novice=(
                    "Back to the whole map at the end of the day. Six "
                    "hours of calls have used half of the 12 hours Dell "
                    "gives, so half the charge is left. To sum up whose "
                    "numbers these were: the 2.5 metre range, the four "
                    "microphones, the two connections and the battery "
                    "hours are Dell's. The rooms, the half metre, the "
                    "decibels and the echo canceller's memory are this "
                    "twin's estimates, and the room view on the main page "
                    "lets you compare three rooms."
                ),
                standard=(
                    "The whole map again. Six hours of calls leave 50 % "
                    "of the charge, six of Dell's twelve talk hours. The "
                    "pickup range, the connections and the run times are "
                    "Dell's; the rooms, the critical distances, the "
                    "residual echo and the filter lengths are the twin's "
                    "estimates, and the room view compares three rooms."
                ),
                expert="6 h talk: 50 % left (Dell's 12 h). Room figures are estimates.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=6,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="sl525-tour",
        title="One meeting",
        intro=L(
            novice=(
                "A guided walk through one meeting on a speakerphone, "
                "narrated beat by beat: who is in range, who is close "
                "enough, and what the room does to both. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one meeting on a speakerphone "
                "whose reach the room decides. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated meeting trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PuckAnatomy) -> TourResponse:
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
