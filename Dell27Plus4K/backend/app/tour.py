"""The narrated tour: one connection, from no cable to the trade it forces.
Pure data (``twinkit.tour``); the frontend player owns the clock.

The signature beat, ``cable-decides-the-picture``, is pinned to the trace step
where 120 Hz survives and 10 bits does not.

Layers: 0 the desk and cables, 1 the sockets, controller, speakers and power,
2 the picture path.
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

SIGNATURE_STEP_ID = "cable-decides-the-picture"


def layer_map(anatomy: LinkAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"source", "videolink"}:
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
            standard="The full request does not fit. What can this laptop still have on DisplayPort?",
            novice="Both wishes at once are too big for the cable. What do you think the laptop can still get?",
            expert="4K120 10 bpc fails on HBR3. What survives?",
        ),
        choices=[
            TourChoice(text=L(
                standard="120 Hz at 8 bits, or 60 Hz at 10 bits",
                novice="120 pictures a second with coarser colour, or 60 a second with fine colour",
                expert="120/8 or 60/10",
            ), correct=True),
            TourChoice(text=L(
                standard="Both, at a lower resolution chosen by the monitor",
                novice="Both wishes, with the screen quietly making the picture less sharp",
                expert="Both, scaled",
            ), correct=False),
            TourChoice(text=L(
                standard="Nothing: the screen stays dark until the cable is changed",
                novice="Nothing at all: the screen stays black until you change the cable",
                expert="No picture",
            ), correct=False),
        ],
        explanation=L(
            standard="The laptop keeps one of the two: 120 Hz at 8 bits uses 25.82 of 25.92 Gb/s, and 60 Hz at 10 bits uses 16.00.",
            novice="The laptop can keep one wish. 120 pictures a second with coarser colour needs 25.82 of the 25.92 gigabits; 60 a second with fine colour needs 16.00.",
            expert="25.82 or 16.00 of 25.92 Gb/s.",
        ),
    )

    steps = [
        beat("one-laptop-one-monitor", "One laptop, one monitor", [], 0, 0, whole_map(anatomy),
             "A laptop, two possible cables and Dell's 27-inch 4K monitor. The monitor is asleep at 0.4 W by Dell's page. Keep an eye on the cable.",
             "Here is a laptop, two kinds of cable, and Dell's 27-inch screen, which is asleep and using less than half a watt. The thing to watch is the cable in the middle.",
             "S2725QS, standby, no link."),
        beat("the-monitor-says-what-it-can-do", "The monitor says what it can do", ["controller", "dp-in"], 0, 2,
             frame("cable-dp", "dp-in", "controller"),
             "The laptop plugs in by DisplayPort and reads the monitor's list of modes, up to 3840 x 2160 at 120 Hz. Dell's guide gives the 60 Hz timing for this socket but no 120 Hz one.",
             "The laptop is plugged in and reads a short list stored inside the screen: how sharp a picture it takes, and how often. Dell's guide spells out the timing for 60 pictures a second on this socket, but not for 120.",
             "EDID read; 4K120 DP timing unpublished."),
        beat("the-size-of-the-pipe", "The size of the pipe", ["cable-dp"], 0, 3,
             frame("laptop", "cable-dp", "dp-in"),
             "The link trains at DisplayPort 1.4's fastest rate and carries 25.92 Gb/s of picture. Nothing inside the monitor changes that number.",
             "The two ends settle on the fastest speed this kind of cable offers: 25.92 gigabits of picture a second. Nothing the screen does can make the cable wider.",
             "HBR3 x4, 25.92 Gb/s."),
        beat("both-headlines-at-once", "Both headline figures at once", ["cable-dp", "gpu-link"], 0, 5,
             frame("laptop", "cable-dp"),
             "The laptop asks for 120 Hz and 10 bits together. That needs 32.27 Gb/s by the estimated timing, 124.5% of the link. Dell does not say the monitor accepts compression.",
             "The laptop asks for both promises together. That needs about 32 gigabits a second, a quarter more than the cable has. Squeezing the picture might fix it, but Dell does not say this screen can unpack it.",
             "32.27 Gb/s, 124.5%. DSC unstated.", question=question),
        beat(SIGNATURE_STEP_ID, "The cable decides what the panel shows",
             ["cable-dp", "dp-in", "panel"], 0, 6, whole_map(anatomy),
             "The picture arrives at 120 Hz with 8 bits per colour, 25.82 of 25.92 Gb/s. The panel is the same panel; the cable chose which promise it keeps. The fit is tight and rests on an estimated timing.",
             "The screen lights up: 120 pictures a second, with coarser colour. It uses 25.82 of the 25.92 gigabits, so it only just fits. The screen has not changed. The cable chose which of the two promises you get.",
             "120/8 at 99.6%. Estimated timing.", ms=30_000),
        beat("or-sixty-with-ten-bits", "Or fine colour at 60", ["cable-dp", "panel"], 0, 7,
             frame("cable-dp", "dp-in", "scaler", "panel"),
             "At 60 Hz the same cable carries 10 bits with room to spare: 16.00 Gb/s. Whether the panel shows those 10 bits natively is not published.",
             "Choose 60 pictures a second instead and the fine colour fits easily, at 16 gigabits a second. Dell does not say whether the screen shows each of those fine steps directly.",
             "60/10: 16.00 Gb/s."),
        beat("hdmi-an-open-question", "HDMI: an open question", ["cable-hdmi", "hdmi-1", "panel"], 0, 9,
             frame("laptop", "cable-hdmi", "hdmi-1", "scaler", "panel"),
             "Over HDMI the 120 Hz mode is listed, at 1,188 MHz. Ten bits would fit the fastest Fixed Rate Link, but Dell does not publish the rate, so the depth is left open.",
             "Over the HDMI cable, 120 pictures a second works. Whether the fine colour comes too depends on the cable's speed setting, and Dell does not say which it is. So this page does not guess.",
             "4K120 HDMI; FRL rate unpublished."),
        beat("read-the-settings", "Read your display settings", [], 0, 9, whole_map(anatomy),
             "The box lists two figures. A display settings page shows which of them the computer is actually sending. Check the refresh rate and the colour depth there.",
             "The box lists two good numbers. Your computer's display settings show which you are really getting. It is worth a look at both the pictures per second and the colour setting.",
             "Verify Hz and bpc at the source."),
    ]

    return Tour(
        id="s2725qs-tour",
        title="The cable decides",
        intro=L(
            standard="A narrated walk through one connection. Pause to explore; Resume tour brings the camera back.",
            novice="A guided walk through what happens when a laptop is plugged into this screen. Watch it play, or pause and click anything to look closer.",
            expert="Narrated link negotiation.",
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
