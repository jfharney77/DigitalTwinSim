"""The narrated tour: one cable, its four fast pairs, and the two ways the
monitor's setting spends them. Pure data (``twinkit.tour``); the frontend
player owns the clock.

The signature beat, ``four-pairs-two-ways``, is pinned to the trace step where
the setting is flipped: all four pairs carry picture and the hub drops to
USB 2.0.

Layers: 0 the desk and the wires, 1 the sockets, the pair assignment, the hub
and power, 2 the picture path.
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
from .models import LinkAnatomy

SIGNATURE_STEP_ID = "four-pairs-two-ways"


def layer_map(anatomy: LinkAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"source", "link", "videolink", "usblink", "peripheral"}:
            layers[region.id] = 0
        elif region.kind in {"scaler", "panel", "backlight"}:
            layers[region.id] = 2
        else:
            layers[region.id] = 1
    return layers


def build_tour(anatomy: LinkAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    def beat(sid: str, title: str, ids: list[str], layer: int, cursor: int, camera: CameraTarget,
             standard: str, novice: str, expert: str, question: TourQuestion | None = None,
             ms: int = 24_000) -> TourStep:
        return TourStep(
            id=sid, title=title, script=L(standard=standard, novice=novice, expert=expert),
            camera=camera, region_ids=ids, layer_reveal=layer, trace_cursor=cursor,
            duration_ms=ms, question=question,
        )

    question = TourQuestion(
        prompt=L(
            standard="The setting is about to change to High Resolution. On this DisplayPort 1.4 laptop, what happens?",
            novice="The setting is about to be switched to High Resolution, on this newer laptop. What do you think changes?",
            expert="HBR3 host, High Data Speed to High Resolution. Effect?",
        ),
        choices=[
            TourChoice(text=L(
                standard="The hub drops to USB 2.0, and Dell's guide lists the same 8-bit, 60 Hz picture",
                novice="The webcam and network get slower, and the guide lists the same picture as before",
                expert="Hub to USB 2.0; listed mode unchanged",
            ), correct=True),
            TourChoice(text=L(
                standard="The picture gains 10-bit colour and the hub keeps its speed",
                novice="The colours get finer and nothing else changes",
                expert="10 bpc, hub unchanged",
            ), correct=False),
            TourChoice(text=L(
                standard="The refresh rate rises above 60 Hz",
                novice="The screen is redrawn more than 60 times a second",
                expert="Above 60 Hz",
            ), correct=False),
        ],
        explanation=L(
            standard=(
                "All four pairs carry picture, so the hub is left USB 2.0 and the network port about 0.3 Gb/s "
                "(estimate). Dell's table lists 8 bits at 60 Hz for USB-C under either setting."
            ),
            novice=(
                "All four fast lines now carry the picture, so the webcam and network are left with the slow "
                "line, about 0.3 gigabits a second by this page's estimate. Dell's guide lists the same "
                "picture for this cable under either setting."
            ),
            expert="4 lanes; hub USB 2.0, about 0.3 Gb/s (est.). Guide: 8 bpc, 60 Hz either way.",
        ),
    )

    pairs = ["pair-1", "pair-2", "pair-3", "pair-4"]
    steps = [
        beat("one-cable-for-everything", "One cable for everything", [], 0, 0, whole_map(anatomy),
             "A laptop, a 49-inch monitor, and the wires between them. One USB-C cable can carry the picture, the hub's data and up to 90 W. The monitor is asleep at 0.3 W, with a webcam and a network cable already in its hub.",
             "Here is a laptop and a very wide screen. A single cable between them can carry the picture, charge the laptop, and connect the webcam and network cable that are plugged into the screen. The screen is asleep for now.",
             "U4924DW, standby, hub populated."),
        beat("five-pairs-in-one-cable", "Five pairs in one cable", pairs + ["usb2-pair"], 0, 1,
             frame("usbc-out", "pair-1", "usb2-pair", "usbc-in"),
             "The cable is drawn opened up. Four fast pairs can each carry a DisplayPort lane or USB 3. A fifth pair carries USB 2.0 and nothing else. The laptop is now charging, and the picture has not started.",
             "The cable is drawn opened up so you can see inside. There are four fast lines, which can carry picture or fast data, and one slow line that only ever carries slow data. The laptop is charging. There is no picture yet.",
             "4 SuperSpeed pairs + D+/D-. PD up, no lanes yet."),
        beat("two-for-picture-two-for-data", "Two for the picture, two for data", pairs + ["prioritization"], 0, 2,
             frame("pair-1", "usb2-pair", "usbc-in", "prioritization"),
             "On High Data Speed two pairs are DisplayPort lanes and two carry USB 3.2. On this laptop two lanes hold 12.96 Gb/s, and the 60 Hz picture at 8 bits needs 11.26, so it fits at 86.9%. The network port has its full 2.5 Gb/s.",
             "The setting is on High Data Speed. Two fast lines carry the picture and two carry data. The picture needs 11.26 gigabits a second and the two lines hold 12.96, so it fits. The network socket gets its full speed.",
             "2 x HBR3: 11.26 of 12.96 Gb/s. USB 3.2, 2.5GbE."),
        beat("ten-bits-need-more-than-two-lanes", "Ten bits need more than two lanes", pairs + ["panel"], 0, 3,
             frame("pair-1", "usb2-pair", "usbc-in", "prioritization", "scaler", "panel"),
             "The box says 1.07 billion colours, which is 10 bits per colour. That stream is 14.07 Gb/s, 108.6% of two lanes, so it is not sent. Dell mentions no compression for this monitor.",
             "The box promises 1.07 billion colours. Sending that many needs 14.07 gigabits a second, and the two picture lines hold 12.96. It does not fit, so the colour stays as it was. Dell does not say this screen can squeeze a picture to make it fit.",
             "10 bpc: 108.6% of 2 x HBR3. DSC unstated.", question=question),
        beat(SIGNATURE_STEP_ID, "Four pairs, two ways to spend them",
             pairs + ["usb2-pair", "prioritization", "ethernet"], 0, 4, whole_map(anatomy),
             "High Resolution gives all four pairs to the picture, and the hub is left the USB 2.0 pair: the network port falls to about 0.3 Gb/s, an estimate. The same four pairs, spent the other way. On this laptop Dell's table lists the same 8-bit picture under both settings, so the change only costs the hub.",
             "Now the setting is High Resolution. All four fast lines carry the picture, and the webcam and network are left with the one slow line. The network drops to about 0.3 gigabits a second, by this page's estimate. These are the same four lines as before, shared out differently. On this laptop Dell's guide lists the same picture either way, so the switch only slows things down.",
             "4 lanes; hub USB 2.0, GbE about 0.3 Gb/s (est.). Guide lists 8 bpc either way.", ms=30_000),
        beat("the-older-laptop-must-choose", "The older laptop must choose", ["laptop"] + pairs, 0, 6,
             frame("laptop", "pair-1", "usb2-pair", "usbc-in"),
             "A DisplayPort 1.2 laptop has slower lanes. On High Data Speed its two lanes hold 8.64 Gb/s and Dell lists 30 Hz. On High Resolution, shown here, four lanes bring back 60 Hz and the hub is on USB 2.0. One cable gives this laptop 60 Hz or a fast hub, not both.",
             "An older laptop sends the picture more slowly on each line. With two lines for the picture, the screen is redrawn only 30 times a second. With all four, shown here, it is back to 60, but the webcam and network are slow again. On one cable, this laptop gets smooth motion or fast data, not both.",
             "HBR2: 2 lanes 30 Hz, or 4 lanes 60 Hz with USB 2.0."),
        beat("two-cables-nothing-traded", "Two cables, nothing traded", ["cable-dp", "cable-data", "dp-in", "data-in"], 0, 7,
             whole_map(anatomy),
             "A DisplayPort cable takes the picture, with the 10-bit colour Dell lists for that input, and a second USB-C cable gives the hub USB 3 on the data-only port. Nothing is given up. The laptop needs its own charger: Dell lists 90 W only on the other USB-C port.",
             "With two cables nothing has to be shared. One cable carries only the picture, with the finer colour, and the other carries only the data, at full speed. The catch is that the laptop now needs its own charger, because Dell lists charging only on the single-cable socket.",
             "DP 4 lanes 8+2 FRC; hub on data-only upstream. No PD listed."),
        beat("which-setting", "Which setting to use", [], 0, 7, whole_map(anatomy),
             "Dell's guide gives the rule: High Data Speed on a DisplayPort 1.4 laptop, High Resolution on DisplayPort 1.2 or older. If the network is slow or drops, the guide says to check this setting first.",
             "Dell's guide gives a simple rule. On a newer laptop, choose High Data Speed. On an older one, choose High Resolution and accept slower data. If the network through the screen is slow, this setting is the first thing to check.",
             "HBR3: High Data Speed. HBR2: High Resolution."),
    ]

    return Tour(
        id="u4924dw-tour",
        title="Four pairs, two ways",
        intro=L(
            standard="A narrated walk through one desk on one cable, then two. Pause to explore; Resume tour brings the camera back.",
            novice="A guided walk through what one cable between a laptop and this screen can and cannot carry at once. Watch it play, or pause and click anything to look closer.",
            expert="Narrated lane assignment.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LinkAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
