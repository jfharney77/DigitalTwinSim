"""The narrated tour of the PowerEdge T360: pure data.

Seven beats around a small tower, pinned to the engine's trace. The signature
beat, ``one-card-sets-the-room``, sits on the trace step where the NVIDIA A2
goes in. Layers ride with the tour:

    0  seen from outside: room, socket, drive bay, supplies
    1  side panel off: system fan, management, ports, slots, card fan
    2  the processor and memory on the board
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
from .models import TowerAnatomy

SIGNATURE_STEP_ID = "one-card-sets-the-room"

_OUTSIDE, _PANEL_OFF, _ON_THE_BOARD = 0, 1, 2
_PSUS = ["psu-1", "psu-2"]
_DIMMS = ["dimm-1", "dimm-2", "dimm-3", "dimm-4"]


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"cpu", "memory"}:
            layers[region.id] = _ON_THE_BOARD
        elif region.kind in {"room", "outlet", "power", "storage"}:
            layers[region.id] = _OUTSIDE
        else:
            layers[region.id] = _PANEL_OFF
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-tower-in-an-office",
            title="A server for an office with no server room",
            script=L(
                novice="This is a Dell PowerEdge T360, seen from the side with the front on the left. It is a small server shaped like a tall PC. The drawing includes the room's air at both ends and one ordinary wall socket, because for a server that stands next to people, those are part of the design. Nothing is plugged in yet.",
                standard="The Dell PowerEdge T360 from the side: one processor, four memory slots, a bay of drives. A tower is for a site with no server room, so the drawing includes the room's air and one 120 V socket. This is Dell's quietest tested build, unplugged.",
                expert="T360, side view. Room air and one 120 V outlet on the map. Quietest config, no AC.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=_OUTSIDE, trace_cursor=0, duration_ms=22_000,
        ),
        TourStep(
            id="a-desk-machine",
            title="Quiet enough for a desk",
            script=L(
                novice="Switched on, it gives off 3.6 bels doing nothing and 3.8 working. Bels measure sound given off; one more bel is ten times as much. Dell sorts places into five kinds, and this version is allowed in the strictest one, on a desk beside a person. The counter, rooms ruled out, reads zero.",
                standard="Running, the quietest build measures 3.6 bels idle and 3.8 operating, inside category 1's limits of 4.7 and 5.0, the table-top office. Rooms ruled out is zero, and the 450 W supply takes at most 6.5 A from a circuit that carries 12.",
                expert="3.6/3.8 B, cat 1. 6.5 A max of 12.",
            ),
            camera=frame("psu-1", "wall-outlet", "idrac", "fan-system"), region_ids=["wall-outlet", "psu-1", "fan-system"],
            layer_reveal=_PANEL_OFF, trace_cursor=1, duration_ms=24_000,
        ),
        TourStep(
            id="more-of-everything",
            title="Filling it up",
            script=L(
                novice="We give it the fastest processor, four memory modules, eight drives and a better drive controller. It is still a desk machine: 3.5 bels doing nothing and 4.7 working. Adding parts has not, so far, changed which rooms it can live in.",
                standard="A 95 W processor, four 32 GB modules, eight drives and a PERC H755: 3.5 bels idle and 4.7 operating, still category 1. The 95 W part takes a bigger heat sink, not a louder fan. So far no choice has moved the room.",
                expert="Max storage: 3.5/4.7 B, cat 1. 95 W: HPR heat sink, STD fan.",
            ),
            camera=frame("drive-bay", "cpu", *_DIMMS), region_ids=["drive-bay", "cpu", *_DIMMS],
            layer_reveal=_ON_THE_BOARD, trace_cursor=3, duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice="Next, one small graphics card goes in. It takes 60 watts, less than the processor. Which kinds of place can the server still live in?",
                    standard="Next a 60 W NVIDIA A2 goes into slot 2. Where can this build live afterwards?",
                    expert="Add a 60 W A2. Category?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="Still on a desk: 60 watts is small.",
                        standard="Still a desk: the card draws only 60 W.",
                        expert="Cat 1: 60 W.",
                    )),
                    TourChoice(text=L(
                        novice="On the floor of an office, a little louder.",
                        standard="On the floor of an office, category 2.",
                        expert="Cat 2.",
                    )),
                    TourChoice(text=L(
                        novice="Only in a room nobody sits in: 7.5 bels, category 5.",
                        standard="Only the unattended data center: 7.5 bels, category 5.",
                        expert="7.5 B, category 5.",
                    ), correct=True),
                ],
                explanation=L(
                    novice="Dell's table gives 7.5 bels working with the card and 4.7 for the full build without it. That is about 631 times as much sound. The watts did not tell you: the card brings its own fan.",
                    standard="Dell prints 7.5 bels operating for the GPU build against 4.7 without it, about 631 times the sound power, and calls it category 5. Watts alone would not have told you.",
                    expert="7.5 vs 4.7 B, 631x; category 5 (Table 26).",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One card sets the room",
            script=L(
                novice="In goes the card, with its own fan and plastic duct. Working, the server now gives off 7.5 bels. Dell calls that a room nobody sits in. Four of the five kinds of place are ruled out. The processor, the memory and the drive controller are the same as before; the drives are different. One small card chose the room.",
                standard="The A2 goes into slot 2 and brings the HPR PCI fan and shroud with it. Operating sound is 7.5 bels, 63 dB(A) at the bystander position, idle 5.4: category 5, unattended data center. Rooms ruled out: four. Same processor, memory and controller as before, different drives. In a tower, one card can choose the room.",
                expert="A2 + HPR PCI fan: 5.4/7.5 B, 63 dB(A), cat 5, roomsRuledOut 4.",
            ),
            camera=whole_map(anatomy), region_ids=["slot-2", "fan-card", "room-exhaust"],
            layer_reveal=_ON_THE_BOARD, trace_cursor=4, duration_ms=38_000,
        ),
        TourStep(
            id="one-room-back",
            title="Capping buys one room back",
            script=L(
                novice="Dell has a setting that holds the card back, so that it may do up to a fifth less work. The sound falls to 5.9 bels. One kind of room comes back, the attended equipment room. Three are still ruled out, so it is still not an office machine.",
                standard="Power capping limits GPU performance by up to 20% and brings operating sound to 5.9 bels, category 4. That is about 40 times less sound power and one room back, and three rooms are still ruled out.",
                expert="Capped: 5.9 B, cat 4; perf down by up to 20%.",
            ),
            camera=frame("slot-2", "fan-card", "cpu", "psu-1"), region_ids=["slot-2", "fan-card"],
            layer_reveal=_ON_THE_BOARD, trace_cursor=5, duration_ms=26_000,
        ),
        TourStep(
            id="the-socket-says-no",
            title="The socket refuses a supply",
            script=L(
                novice="Someone asks for the biggest power supply, 700 watts. It only runs from 200 volts or more, and the office socket gives 120. So it is refused, and the two 600 watt supplies stay.",
                standard="A 700 W Titanium supply is refused: Dell's table gives it no low-line rating. A 120 V office build is 450 W or 600 W, and the 600 W takes at most 7.1 A of the circuit's 12.",
                expert="700 W: no 100-120 V rating. Refused.",
            ),
            camera=frame(*_PSUS, "wall-outlet"), region_ids=["wall-outlet", *_PSUS],
            layer_reveal=_ON_THE_BOARD, trace_cursor=6, duration_ms=24_000,
        ),
        TourStep(
            id="the-card-moves-out",
            title="What the office keeps",
            script=L(
                novice="The office takes the card out and keeps the rest. It is a desk machine again, and the video work goes to a machine in a room of its own. Remember that these figures are for a cool room. In a very hot room, working as hard as it can, every version is much louder.",
                standard="Card out: category 1 again, rooms ruled out zero. Remember what the categories are judged on, idle and operating at room temperature. At 35 °C and maximum loading Dell prints 7.1 bels or more for every build.",
                expert="Card out: cat 1. 35 °C max load: all configs 7.1+ B.",
            ),
            camera=whole_map(anatomy), region_ids=[], layer_reveal=_OUTSIDE, trace_cursor=7, duration_ms=26_000,
        ),
    ]

    return Tour(
        id="t360-tour",
        title="One card sets the room",
        intro=L(
            novice="A guided walk through a small office choosing what goes into its server. Watch it, or pause and click anything to look closer; the tour waits for you.",
            standard="A narrated walk through one configuration decision on a one-socket tower. Watch it play, or pause and explore; Resume tour brings the camera back.",
            expert="Narrated T360 configuration decision. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TowerAnatomy) -> TourResponse:
    return TourResponse(tour=build_tour(anatomy), layers=layer_map(anatomy), map_width=anatomy.width, map_height=anatomy.height)


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
