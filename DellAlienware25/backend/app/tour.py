"""The narrated tour: one PC on two cables, and what each port lets through.
Pure data (``twinkit.tour``); the frontend player owns the clock.

The signature beat, ``the-port-sets-the-hertz``, is pinned to the trace step
where HDMI carries 255 Hz with the pixel clock at the port's ceiling.

Layers: 0 the desk and cables, 1 the sockets, controller, USB hub and power,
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

SIGNATURE_STEP_ID = "the-port-sets-the-hertz"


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
            standard="320 Hz does not fit the HDMI port. What is the most it can carry, and what gives way?",
            novice="The HDMI socket cannot send 320 redraws a second. What do you think it can manage, and what has to shrink?",
            expert="320 Hz fails on TMDS. What fits, and at what cost?",
        ),
        choices=[
            TourChoice(text=L(
                standard="255 Hz, by shortening the blank between frames",
                novice="255 a second, by shortening the pause between pictures",
                expert="255 Hz, shorter v blank",
            ), correct=True),
            TourChoice(text=L(
                standard="320 Hz, at a lower resolution chosen by the monitor",
                novice="320 a second, with the screen quietly making the picture less sharp",
                expert="320 Hz, scaled",
            ), correct=False),
            TourChoice(text=L(
                standard="240 Hz, because HDMI modes come in fixed steps",
                novice="240 a second, because HDMI only has a few fixed speeds",
                expert="240 Hz, fixed steps",
            ), correct=False),
        ],
        explanation=L(
            standard="255 Hz fits at 599.76 of 600 MHz if the blank is 96 lines or fewer. With the standard blank it would need 624.24 MHz.",
            novice="255 a second fits, using 599.76 of the 600 million dots a second, as long as the pause between pictures is 96 lines or shorter. With the standard pause it would need 624 million.",
            expert="599.76 MHz at v total 1,176; RB2 needs 624.24.",
        ),
    )

    steps = [
        beat("one-pc-one-monitor", "One PC, one monitor", [], 0, 0, whole_map(anatomy),
             "A PC, two possible cables and the Alienware 25. Dell lists the panel at 320 Hz, and then lists 255 Hz on HDMI. Keep an eye on the cable.",
             "Here is a PC, two kinds of cable, and a 25-inch gaming screen. Dell says the screen redraws 320 times a second, but only 255 through its HDMI sockets. The thing to watch is the cable.",
             "AW2525HM: 320 Hz DP, 255 Hz HDMI."),
        beat("a-mode-is-a-pixel-clock", "A mode is a pixel clock", ["cable-hdmi", "hdmi-1", "edid"], 0, 1,
             frame("pc", "cable-hdmi", "hdmi-1", "edid"),
             "The PC plugs in by HDMI. A picture goes down the cable one pixel at a time: pixels in a line, lines in a frame, frames a second. Multiply them and you have the pixel clock. Dell says this port runs in TMDS mode, which stops at 600 MHz.",
             "The PC is plugged in by HDMI. A picture travels down the cable one dot at a time. Dots in a line, times lines in a picture, times pictures a second, gives the dots a second the cable must carry. This HDMI socket stops at 600 million.",
             "Clock = h total x v total x Hz. TMDS ceiling 600 MHz."),
        beat("three-twenty-does-not-fit", "320 Hz does not fit", ["cable-hdmi", "gpu-out"], 0, 2,
             frame("pc", "cable-hdmi", "hdmi-1"),
             "The PC asks for 320 Hz. By the twin's estimate of the timing that is 810.88 MHz, 135.1% of the port. Nothing is sent.",
             "The PC asks for 320 redraws a second. That works out at about 811 million dots a second, a third more than the socket carries. The screen stays dark.",
             "810.88 MHz, 135.1% of TMDS.", question=question),
        beat(SIGNATURE_STEP_ID, "The port sets the hertz",
             ["cable-hdmi", "hdmi-1", "panel"], 0, 4, whole_map(anatomy),
             "The picture arrives at 255 Hz with the pixel clock at 599.76 of 600 MHz. To fit, the blank between frames can be 96 lines at most. The panel could go faster; the port set the rate. The exact timing is the twin's tightest fit, since Dell's table was not read.",
             "The screen lights up at 255 redraws a second. The cable is full: 599.76 of its 600 million dots a second. To squeeze in, the pause between pictures is 96 lines or shorter. The screen could go faster. The socket decided the number.",
             "255 Hz, 599.76 MHz, v blank <= 96 lines. Tightest fit, not Dell's table.", ms=30_000),
        beat("a-wider-pipe", "A wider pipe", ["cable-dp", "dp-in"], 0, 5,
             frame("pc", "cable-dp", "dp-in"),
             "The cable is swapped for DisplayPort. The link trains at its fastest rate and carries 25.92 Gb/s of picture, room for a 1,080 MHz pixel clock at 8 bits per colour.",
             "Now the DisplayPort cable. The two ends settle on its fastest speed, which has room for 1,080 million dots a second, nearly twice the HDMI socket.",
             "HBR3 x4: 25.92 Gb/s, 1,080 MHz at 8 bpc."),
        beat("three-twenty-arrives", "320 Hz arrives", ["cable-dp", "dp-in", "scaler"], 0, 6,
             frame("cable-dp", "dp-in", "scaler", "panel"),
             "The same 320 Hz request now uses 75.1% of the link, 19.46 Gb/s, and the picture appears. Nothing about the panel changed between the two cables.",
             "The PC asks for 320 again and this time it fits, using about three quarters of the cable. The picture appears. The screen is the same screen; only the cable changed.",
             "19.46 of 25.92 Gb/s, 75.1%."),
        beat("the-rate-sets-the-scan", "The rate sets how fast the picture is drawn", ["panel", "scaler"], 2, 6,
             frame("scaler", "panel", "backlight"),
             "A frame is drawn from the top line down. At 320 Hz a line takes 2.466 microseconds, so the middle of the screen is reached in 1.332 ms. At HDMI's 255 Hz it took 1.801 ms. The refresh rate is also the speed of the scan.",
             "Each picture is painted from the top line down. At 320 redraws a second the paint reaches the middle of the screen in 1.332 thousandths of a second. At 255 over HDMI it took 1.801. A faster redraw rate also means each picture is painted faster.",
             "Line 2.466 us; mid-screen 1.332 ms against 1.801 ms."),
        beat("room-for-ten-bits", "Room to spare", ["cable-dp", "panel"], 2, 7, whole_map(anatomy),
             "Even with 10 bits per colour, 320 Hz is 24.33 Gb/s, 93.9% of the link, with no compression. Check the refresh rate in your display settings: on HDMI this monitor will show 255 at most.",
             "Even with finer colour the cable is 93.9% full, so nothing has to be squeezed. One thing to check on your own desk: open the display settings and see which number you are getting. On HDMI it will be 255 at most.",
             "10 bpc: 24.33 Gb/s, 93.9%. Verify Hz at the source."),
    ]

    return Tour(
        id="aw2525hm-tour",
        title="Where each hertz comes from",
        intro=L(
            standard="A narrated walk through one PC on two cables. Pause to explore; Resume tour brings the camera back.",
            novice="A guided walk through what happens when a PC is plugged into this screen with each of its two cables. Watch it play, or pause and click anything to look closer.",
            expert="Narrated mode negotiation, HDMI then DP.",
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
