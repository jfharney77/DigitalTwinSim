"""The narrated tour: a cable goes in, then a chair rolls back. Pure data
(``twinkit.tour``); the frontend player owns the clock.

The signature beat, ``resolution-is-an-angle``, is pinned to the trace step
where this panel's pixel is one arc minute wide, at 390 mm.

Layers: 0 the desk, cables and viewer, 1 the sockets, controller, camera, hub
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

SIGNATURE_STEP_ID = "resolution-is-an-angle"


def layer_map(anatomy: LinkAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"source", "videolink", "user"}:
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
            standard="The chair rolls back from 300 mm. Where does a 20/20 eye stop separating this panel's pixels?",
            novice="The chair is about to roll back. How far do you think it gets before an eye with normal sight can no longer pick out single dots on this screen?",
            expert="D at which 0.1134 mm subtends 1 arc minute?",
        ),
        choices=[
            TourChoice(text=L(
                standard="About 390 mm, closer than anyone sits",
                novice="About 390 mm, closer than anyone normally sits",
                expert="390 mm",
            ), correct=True),
            TourChoice(text=L(
                standard="About 635 mm, a normal desk distance",
                novice="About 635 mm, a normal distance for a desk",
                expert="635 mm",
            ), correct=False),
            TourChoice(text=L(
                standard="Past a metre; 6K pixels show from any desk",
                novice="More than a metre; you can see the dots from any desk",
                expert="Over 1 m",
            ), correct=False),
        ],
        explanation=L(
            standard="A pixel 0.1134 mm wide is one arc minute at 390 mm. A 32-inch 4K panel's pixel reaches that at 624 mm.",
            novice="A dot 0.1134 mm wide looks one sixtieth of a degree across from 390 mm. A 4K screen of this size has bigger dots, and they get there at 624 mm.",
            expert="0.1134 / tan(1') = 389.8 mm; 4K at 624.3 mm.",
        ),
    )

    steps = [
        beat("one-desk", "One desk, one chair", [], 0, 0, whole_map(anatomy),
             "A computer, two cables, the UltraSharp 32 6K and somebody looking at it. The panel has 21 million pixels. Follow two things: what the cable must carry, and what the eye can make of it.",
             "Here is a computer, two cables, a 32-inch screen with 21 million dots, and a person looking at it. Two things matter. One is whether a cable can carry so many dots. The other is whether an eye can see them.",
             "U3224KB: 6144 x 3456, 0.1134 mm."),
        beat("too-big-for-thunderbolt", "Too big for the Thunderbolt cable", ["cable-tb", "tb-in", "gpu-out"], 0, 1,
             frame("pc", "cable-tb", "tb-in"),
             "On Thunderbolt 4 the picture travels as DisplayPort 1.4, which carries 25.92 Gb/s. The picture needs 41.36. So the computer compresses it and the monitor unpacks it. Dell's guide lists this input at 60 Hz with DSC.",
             "The Thunderbolt cable has room for 25.92 gigabits of picture a second. This picture needs 41.36. It does not fit, so the computer squeezes it first and the screen unpacks it. Dell's guide says the same.",
             "HBR3 25.92 Gb/s against 41.36: DSC."),
        beat("wide-enough", "A cable that is wide enough", ["cable-mdp", "mdp-in"], 0, 2,
             frame("pc", "cable-mdp", "mdp-in"),
             "The Mini DisplayPort input runs at UHBR13.5 by Dell's guide: 52.22 Gb/s. The same picture takes 79.2% of it and is sent as it is, at 10 bits per colour.",
             "The Mini DisplayPort cable runs at a faster speed with room for 52.22 gigabits a second. The same picture now fills about four fifths of it, so nothing is squeezed.",
             "UHBR13.5 52.22 Gb/s: 79.2%, uncompressed."),
        beat("dots-up-close", "Up close, the dots show", ["viewer", "panel"], 0, 3,
             frame("panel", "viewer", "scaler"),
             "Now the viewer, 300 mm from the panel. From there one pixel is 1.30 arc minutes wide. A 20/20 eye separates about one arc minute, so this close the pixels can be told apart.",
             "Now the person, 300 mm from the screen. From there one dot looks 1.30 sixtieths of a degree across. Normal sight can separate about one sixtieth, so from this close you could pick out single dots.",
             "300 mm: 1.30 arcmin, 46.2 ppd.", question=question),
        beat(SIGNATURE_STEP_ID, "Resolution is an angle",
             ["viewer", "panel"], 0, 4, whole_map(anatomy),
             "At 390 mm one pixel is one arc minute wide, 60 pixels per degree, and a 20/20 eye stops separating them. The panel did not change. The chair moved 90 mm. What the eye resolves is an angle, and distance sets it.",
             "The chair rolls back to 390 mm, about 15 inches. One dot now looks exactly one sixtieth of a degree across, and from here on the dots blend together. The screen is the same. The chair moved 90 mm. How sharp a screen is depends on where you sit.",
             "390 mm: 1.00 arcmin, 60 ppd. D* = p / tan(1').", ms=30_000),
        beat("the-4k-panel-catches-up", "At a desk, 4K gets there too", ["viewer", "panel"], 0, 6,
             frame("panel", "viewer", "backlight"),
             "At 635 mm, a 25-inch desk distance, a 32-inch 4K panel reaches 61.0 pixels per degree and its pixels merge as well. This one is at 97.7. From a normal desk the extra pixels of 6K are not seen as pixels.",
             "At 635 mm, a common desk distance, a 4K screen of the same size reaches 61 dots to the degree, so its dots have merged too. This screen is at 97.7. From a normal seat you cannot see the extra dots of 6K as dots.",
             "635 mm: 97.7 ppd against 61.0."),
        beat("what-6k-buys", "What 6K buys", ["pc", "panel"], 2, 9, whole_map(anatomy),
             "So what are they for? At 2x scaling the desktop is 3072 x 1728, with four physical pixels to each logical one. A 4K panel at 2x has 1920 x 1080. This desktop is 1.44 times a 4K panel's 2560 x 1440, and it gets there with whole-number scaling.",
             "So what are the extra dots for? Drawn at double size, this screen gives a desktop of 3,072 by 1,728, with four real dots to every desktop dot, which keeps text edges clean. A 4K screen at double size has room for only 1,920 by 1,080.",
             "2x: 3072 x 1728; 1.44x a 1.5x-scaled 4K."),
        beat("the-420-watts", "The 420 W on the page", ["psu", "usb-hub"], 2, 9,
             frame("psu", "usb-hub", "backlight"),
             "One more number. Dell's page lists 56.73 W in on mode and also 420 W as typical. Dell's guide says 420 W is the maximum, at full brightness with every USB port loaded, including 140 W to a laptop. Measure your own desk with a tape: 390 mm is the number to compare.",
             "One last number. Dell's page says the screen uses about 57 watts, and also shows 420 watts. Dell's guide explains the 420: it is the most the screen can ever draw, with a laptop charging from it and every USB socket in use. And if you want to check this page, take a tape measure to your own desk. 390 mm is the distance to compare.",
             "56.73 W on; 420 W max with all ports loaded."),
    ]

    return Tour(
        id="u3224kb-tour",
        title="Pixels at the chair",
        intro=L(
            standard="A narrated walk through a cable going in and a chair rolling back. Pause to explore; Resume tour brings the camera back.",
            novice="A guided walk through what happens when this screen is plugged in and someone moves their chair back from it. Watch it play, or pause and click anything to look closer.",
            expert="Narrated link budget and viewing-distance sweep.",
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
