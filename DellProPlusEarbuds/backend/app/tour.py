"""The narrated tour of the Dell Pro 5 Earbuds (EB525): pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that follow one day across the map, from a closed case with five remembered
hosts, through the two links, to the moment a call takes the audio from the
music, and back into the case. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``one-host-heard``: a call rings on the laptop while
the phone is playing, two hosts want the ears, and exactly one is heard.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model. The peel goes from the outside in:

    0  what sits on the desk: the case and the management software
    1  the hosts, the receiver and the two radio paths
    2  inside the earbuds: the controller, speakers, mode and microphones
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
from .models import EarbudAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "one-host-heard"

_DESK = 0
_LINKS = 1
_INSIDE = 2


def layer_map(anatomy: EarbudAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"charger", "management"}:
            layers[region.id] = _DESK
        elif region.kind in {"host", "usb", "radio"}:
            layers[region.id] = _LINKS
        else:
            layers[region.id] = _INSIDE
    return layers


#: No photographs: none of the product is licensed for this repo.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: EarbudAnatomy) -> Tour:
    """The earbuds tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="five-remembered-none-connected",
            title="Five remembered, none connected",
            script=L(
                novice=(
                    "This is a map of a pair of wireless earbuds and the "
                    "devices around them. The devices are the column on the "
                    "left: a laptop, a phone, a desk PC, and one box that "
                    "stands for two more at home. The earbuds are the group "
                    "of blocks on the right, and their charging case is "
                    "underneath. The earbuds have been introduced to all "
                    "five devices and remember them. That is called "
                    "pairing, and Dell says the earbuds can remember up to "
                    "eight. Right now the case is closed. Remembering is "
                    "not the same as being connected: no device has a live "
                    "link, and nothing can be heard. Five, zero, zero."
                ),
                standard=(
                    "The Dell Pro 5 Earbuds, drawn as a block diagram: "
                    "hosts in a column on the left, the earbuds on the "
                    "right, the charging case below them. Five hosts are in "
                    "the pairing list, of the eight Dell says it holds. The "
                    "case is closed, so the list is all there is: no host "
                    "is connected and no host is heard. A pairing is a "
                    "stored record, not a link."
                ),
                expert=(
                    "EB525 block map. Case closed: paired 5 of Dell's 8, "
                    "connected 0, heard 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="two-paths-to-the-ears",
            title="Two paths to the ears",
            script=L(
                novice=(
                    "The lid is open and the earbuds are in. Two devices "
                    "now connect, each by its own route. The laptop uses a "
                    "tiny USB-C receiver that Dell's guide shows as a part "
                    "of the case and recommends for a computer. The phone "
                    "uses ordinary Bluetooth, the short range radio every "
                    "phone has. Dell says the earbuds can be connected to "
                    "two devices at once, and these are the two. This twin "
                    "counts the receiver as one of them, which Dell does "
                    "not spell out. Both routes end on the same block "
                    "inside the earbuds. Two are connected. Still nothing "
                    "is playing, so nothing is heard."
                ),
                standard=(
                    "Lid open, earbuds in, and two links come up. The "
                    "laptop connects through the USB-C receiver, the mode "
                    "Dell's guide recommends on a computer; the phone "
                    "connects over Bluetooth 5.3. Dell states a maximum of "
                    "two simultaneous connections, and both are now in "
                    "use. Counting the receiver as one of the two is the "
                    "twin's reading. Both paths end on one block in the "
                    "earbuds. Two connected, none heard."
                ),
                expert=(
                    "Receiver link and Bluetooth 5.3 link up: connected 2 "
                    "of Dell's 2. Heard 0."
                ),
            ),
            camera=frame("laptop", "receiver", "receiver-link", "phone",
                         "bluetooth-link", "multipoint"),
            region_ids=["laptop", "receiver", "receiver-link", "phone",
                        "bluetooth-link", "multipoint"],
            layer_reveal=_LINKS,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="paired-is-not-connected",
            title="Paired is not connected",
            script=L(
                novice=(
                    "Look at the devices that were left out. The desk PC "
                    "is in the same room and is on the earbuds' list, but "
                    "it has no link, because both of the two connections "
                    "are taken. The box below it stands for a tablet and a "
                    "PC at home, which are on the list and nowhere near. "
                    "So five devices are remembered and two are connected. "
                    "This is the first of the two gaps the twin is about. "
                    "A long list of paired devices tells you nothing about "
                    "which ones can reach your ears right now."
                ),
                standard=(
                    "The hosts that are not lit. The desk PC is paired and "
                    "in range and holds no link, because Dell's two "
                    "connections are taken. A tablet and a PC at home are "
                    "paired and out of range. Five paired, two connected: "
                    "the first of the twin's two gaps. The pairing list "
                    "says who is known, not who is linked."
                ),
                expert=(
                    "Desk PC paired, in range, unlinked; two more off "
                    "site. Paired 5, connected 2."
                ),
            ),
            camera=frame("phone", "desk-pc", "elsewhere", "bluetooth-link"),
            region_ids=["desk-pc", "elsewhere"],
            layer_reveal=_LINKS,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="music-from-the-phone",
            title="Music from the phone",
            script=L(
                novice=(
                    "Music starts on the phone. For the first time today "
                    "the earbuds have something to play, and the number of "
                    "devices heard goes from zero to one. The sound travels "
                    "over the phone's Bluetooth link, through the block "
                    "where both routes meet, and out of the speakers. That "
                    "route is drawn heavy. The laptop's route is still "
                    "there, drawn thin: it is connected and has nothing to "
                    "say. Five remembered, two connected, one heard."
                ),
                standard=(
                    "The phone plays music and hosts heard goes to one. "
                    "The stream runs over the Bluetooth link, through the "
                    "controller, to the speakers; that path is drawn "
                    "heavy. The laptop's link stays up and idle. The chain "
                    "reads five paired, two connected, one heard."
                ),
                expert="Phone media over Bluetooth. 5 paired, 2 connected, 1 heard.",
            ),
            camera=frame("phone", "bluetooth-link", "multipoint", "speakers"),
            region_ids=["phone", "bluetooth-link", "multipoint", "speakers"],
            layer_reveal=_INSIDE,
            trace_cursor=5,
            duration_ms=28_000,
            # Spec 29: asked after this beat is narrated; the signature beat
            # that follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The phone is playing music. The laptop is also "
                        "connected, and a Teams call now starts ringing on "
                        "it. What do you think reaches your ears?"
                    ),
                    standard=(
                        "The phone is playing. A Teams call now rings on "
                        "the laptop, which is also connected. What is "
                        "heard?"
                    ),
                    expert="Phone media playing; call rings on the laptop. Heard?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Both at once: the music carries on and the "
                            "ringing is mixed on top of it"
                        ),
                        standard="Both: the ringing is mixed over the music",
                        expert="Both, mixed",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Only the call from the laptop: the phone's "
                            "music is paused, so one device is heard"
                        ),
                        standard=(
                            "The laptop's call only: the phone is paused "
                            "and one host is heard"
                        ),
                        expert="Call only; phone paused; one host",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Only the music: the phone was playing first, "
                            "so the call rings on the laptop's own speakers"
                        ),
                        standard=(
                            "The music only: the phone was first, and the "
                            "call rings on the laptop itself"
                        ),
                        expert="Media only; first come, first heard",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The earbuds have one pair of speakers and play one "
                        "device at a time, so the two are never mixed. In "
                        "this twin a call beats music: the phone is paused "
                        "and the laptop is heard. That order is the twin's "
                        "own rule. Dell says two devices can be connected "
                        "at once and does not publish which one wins."
                    ),
                    standard=(
                        "One host is rendered at a time, so nothing is "
                        "mixed. In the twin's model a call outranks media: "
                        "the phone is paused and the laptop is heard. Dell "
                        "states two simultaneous connections and publishes "
                        "no arbitration order, so the order is the twin's."
                    ),
                    expert=(
                        "One host rendered. Call over media is the twin's "
                        "model; Dell's order is unpublished."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A call arrives: still one host heard",
            script=L(
                novice=(
                    "A Teams call rings on the laptop while the phone's "
                    "music is playing. Now two devices want your ears at "
                    "the same moment. The earbuds do not mix them. The "
                    "phone's music is paused, and the heavy line jumps: it "
                    "now runs from the laptop, through the receiver, to "
                    "the speakers. Count again. Five devices remembered. "
                    "Two connected. Two that want to be heard. One heard. "
                    "It was the phone a moment ago and it is the laptop "
                    "now, and it was never both. This is the second gap, "
                    "and it is the point of the twin: being connected does "
                    "not mean being heard. Be clear about whose rule chose "
                    "the laptop. Dell says two devices can be connected at "
                    "once and does not publish which wins. 'A call beats "
                    "music' is this twin's own model. What the switch cost "
                    "is in plain sight: the music stopped."
                ),
                standard=(
                    "A Teams call rings on the laptop during the phone's "
                    "music. Two hosts want the audio and the earbuds "
                    "render one. The phone's stream is paused and the "
                    "heavy path moves to the laptop, through the receiver, "
                    "to the speakers. Five paired, two connected, two "
                    "wanting, one heard: the host changed and the count "
                    "did not. Connected is not heard, which is the twin's "
                    "one idea. The order that chose the laptop, a call "
                    "outranks media, is the twin's own model; Dell states "
                    "two simultaneous connections and publishes no "
                    "arbitration rule. The cost of the switch is the "
                    "paused music."
                ),
                expert=(
                    "Call on laptop preempts phone media. Wanting 2, heard "
                    "1, phone paused. Order is the twin's model, not "
                    "Dell's."
                ),
            ),
            camera=frame("laptop", "receiver", "receiver-link", "phone",
                         "bluetooth-link", "multipoint", "speakers"),
            region_ids=["laptop", "receiver", "receiver-link", "phone",
                        "bluetooth-link", "multipoint", "speakers"],
            layer_reveal=_INSIDE,
            trace_cursor=6,
            duration_ms=42_000,
        ),
        TourStep(
            id="the-way-out-and-the-mode",
            title="The way out, and the listening mode",
            script=L(
                novice=(
                    "The call is answered, and two more blocks matter. "
                    "First, sound now has to travel away from you as well, "
                    "so the microphones switch on. Dell describes the "
                    "microphone as AI powered and built to recognise your "
                    "voice and filter out background noise. That filter "
                    "works only on the way out. Second, a colleague comes "
                    "over, and the wearer holds a pinch for two seconds to "
                    "change from noise cancelling to transparency, which "
                    "lets the room in. Neither change touches the count. "
                    "The laptop is still the one device heard. A listening "
                    "mode is a setting, not another source of sound."
                ),
                standard=(
                    "The call is answered and the uplink opens: "
                    "microphones and the noise model, on the outgoing path "
                    "only. Dell describes the microphone as AI-powered, "
                    "engineered to recognise the wearer's voice and filter "
                    "background noise. A colleague speaks, and a "
                    "two-second pinch and hold moves the listening mode "
                    "from Adaptive ANC to transparency. Neither changes "
                    "the routing: the laptop is still the one host heard. "
                    "The mode is a property of the active state, not a "
                    "host."
                ),
                expert=(
                    "Uplink open through the noise model; mode ANC to "
                    "transparency. Routing unchanged, heard 1."
                ),
            ),
            camera=frame("receiver-link", "multipoint", "speakers",
                         "listening-mode", "mic-model"),
            region_ids=["multipoint", "speakers", "listening-mode", "mic-model"],
            layer_reveal=_INSIDE,
            trace_cursor=8,
            duration_ms=30_000,
        ),
        TourStep(
            id="back-in-the-case",
            title="Back in the case",
            script=L(
                novice=(
                    "The call ended, and in this twin the phone's music "
                    "came back by itself, which is again the twin's rule "
                    "and not something Dell describes. Now the day is "
                    "over. The earbuds go into the case and the receiver "
                    "goes back with them. Both links drop: nothing "
                    "connected, nothing heard. The list still remembers "
                    "the same five devices. Across the whole day the list "
                    "never passed Dell's eight, the links never passed "
                    "Dell's two, and the number heard never passed one. "
                    "Times in this tour were made up for the example, and "
                    "this day's steps leave the battery out."
                ),
                standard=(
                    "The call ended and the phone's music resumed, by the "
                    "twin's rule. Now the earbuds are docked and the "
                    "receiver is stored with them: zero connected, zero "
                    "heard, five still paired. Over the day the list "
                    "stayed within Dell's eight, the links within Dell's "
                    "two, and no state rendered two hosts. Times are "
                    "illustrative and the trace models no battery."
                ),
                expert=(
                    "Docked: paired 5, connected 0, heard 0. Maxima 8, 2 "
                    "and 1 never exceeded."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=10,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="eb525-tour",
        title="One day, one pair of ears",
        intro=L(
            novice=(
                "A guided walk through one day with a pair of earbuds that "
                "several devices all want to use, narrated beat by beat. "
                "Sit back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one day of multipoint audio. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated day trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: EarbudAnatomy) -> TourResponse:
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
