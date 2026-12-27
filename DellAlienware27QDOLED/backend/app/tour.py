"""The narrated tour: the same glass sold with more pixels or more frames,
and the speed at which the better choice changes. Pure data
(``twinkit.tour``); the frontend player owns the clock.

The signature beat, ``pixels-win-slow-frames-win-fast``, is pinned to the
trace step where the two monitors show the same finest detail, 55 mm a
second.

Layers: 0 the desk, the cables and the two pixel strips, 1 the monitor's
sockets, receiver, vent and supply, 2 the panel's five layers.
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
from .models import Anatomy

SIGNATURE_STEP_ID = "pixels-win-slow-frames-win-fast"


def layer_map(anatomy: Anatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"gpu", "videolink", "pixels"}:
            layers[region.id] = 0
        elif region.kind in {"panel", "heatsink"}:
            layers[region.id] = 2
        else:
            layers[region.id] = 1
    return layers


def build_tour(anatomy: Anatomy) -> Tour:
    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    def beat(sid: str, title: str, ids: list[str], cursor: int, camera: CameraTarget,
             standard: str, novice: str, expert: str, question: TourQuestion | None = None,
             ms: int = 24_000) -> TourStep:
        return TourStep(
            id=sid, title=title, script=L(standard=standard, novice=novice, expert=expert),
            camera=camera, region_ids=ids, layer_reveal=0, trace_cursor=cursor,
            duration_ms=ms, question=question,
        )

    question = TourQuestion(
        prompt=L(
            standard="The pan is about to pass 55 mm a second. Above that speed, which monitor shows finer detail on the moving object?",
            novice="The object is about to move faster than 55 millimetres a second. Which screen do you think will show it more sharply then?",
            expert="Above 55 mm/s, which panel resolves more?",
        ),
        choices=[
            TourChoice(text=L(
                standard="The AW2725D, with fewer pixels and 280 frames a second",
                novice="The screen with fewer, bigger dots that shows more pictures a second",
                expert="AW2725D (QHD, 280 Hz)",
            ), correct=True),
            TourChoice(text=L(
                standard="The AW2725Q, because it always has the smaller pixel",
                novice="The 4K screen, because its dots are always smaller",
                expert="AW2725Q (4K, 240 Hz)",
            ), correct=False),
            TourChoice(text=L(
                standard="Neither: they stay equal from here up",
                novice="Neither one. They stay level from here on",
                expert="Equal above the crossover",
            ), correct=False),
        ],
        explanation=L(
            standard=(
                "Above 55 mm a second the 4K panel's movement per frame is larger than the QHD panel's pixel, "
                "so the QHD panel is finer. Above 64.2 mm a second both are set by movement and the gap is "
                "fixed at 280 to 240."
            ),
            novice=(
                "Above 55 millimetres a second, the object moves further between two pictures on the 4K screen "
                "than the width of one dot on the other screen. So the other screen shows it more sharply. "
                "Faster still, only the number of pictures a second matters, and the other screen shows 280 to "
                "the 4K screen's 240."
            ),
            expert="v / 240 > 0.2292 mm above 55.008 mm/s. Above 64.18 mm/s the ratio is 280/240.",
        ),
    )

    stack = ["film", "qd-layer", "blue-layer", "backplane", "graphite"]
    strips = ["strip-q", "strip-d"]
    steps = [
        beat("same-glass-two-ways", "The same glass, sold two ways", strips, 0, whole_map(anatomy),
             "Dell sells two 26.7-inch QD-OLED gaming monitors. The AW2725Q has 3840 x 2160 pixels and shows 240 frames a second. The AW2725D has 2560 x 1440 and shows 280. The two strips at the bottom are their pixels at one scale: 0.153 mm and 0.2292 mm. Standing still, the 4K panel is 1.5 times finer.",
             "Dell sells two gaming screens of the same size. One is cut into more, smaller dots and shows 240 pictures every second. The other has fewer, bigger dots and shows 280. The two rows at the bottom are their dots, magnified by the same amount, so you can see the difference in size. With a still picture, the screen with smaller dots is one and a half times sharper.",
             "AW2725Q 0.153 mm at 240 Hz; AW2725D 0.2292 mm at 280 Hz. 1.50x at rest."),
        beat("five-layers-and-a-heatsink", "Five layers Dell names", stack, 0,
             frame("film", "graphite", "receiver"),
             "Inside the panel Dell names five layers. A blue layer makes the light, pixel by pixel. A printed quantum dot layer turns some of it red and green. An oxide backplane switches each pixel, a film on the front cuts reflections, and a graphite film behind spreads the heat. Each pixel holds its light for the whole frame, and that is what the rest of this tour is about.",
             "The glowing surface of the screen is made of thin layers, and Dell names five of them. One layer makes blue light, a separate speck of it for every dot. The next turns some of that blue into red and green. Behind them is a grid of tiny switches, and behind that a sheet that spreads heat. On the front is a film that cuts reflections. One thing matters for what follows: each dot holds its colour steady until the next picture arrives.",
             "AR film, QD conversion, blue OLED, oxide TFT, graphite spreader. Sample-and-hold."),
        beat("a-frame-is-held", "A frame is held, and the eye keeps moving", strips, 1,
             frame("strip-q", "strip-d"),
             "An object crosses the glass at 20 mm a second. Each frame stands still while the eye follows the object, so the object is smeared over the distance it travels in one frame: 0.083 mm on the 4K panel and 0.071 mm on the other. Both are less than a pixel, so the pixels still set the detail.",
             "Something drifts across the screen at 20 millimetres a second. The screen shows a still picture, holds it, then shows the next. Your eye follows the object smoothly, so while each picture is held the object seems to smear a little. Here the smear is 0.083 millimetres on the 4K screen and 0.071 on the other. Both are smaller than one dot, so the smear does not matter yet.",
             "20 mm/s: 0.083 and 0.071 mm a frame, sub-pixel. Pitch-limited."),
        beat("the-4k-pixel-runs-out", "The 4K pixel stops being the limit", ["strip-q"], 2,
             frame("strip-q", "strip-d"),
             "At 36.7 mm a second the object moves exactly one 4K pixel in a frame, 0.153 x 240. Faster than this the AW2725Q shows the movement, not the pixel. The AW2725D has a larger pixel and a shorter frame, so it reaches the same point later, at 64.2 mm a second.",
             "At 36.7 millimetres a second the object moves exactly one dot on the 4K screen between two pictures. Any faster and the smear is bigger than the dot, so the small dots stop helping. The other screen has bigger dots and shows pictures more often, so it does not reach that point until 64.2 millimetres a second.",
             "36.72 mm/s = 0.153 x 240. QHD threshold 64.18 mm/s.", question=question),
        beat(SIGNATURE_STEP_ID, "Pixels win slow, frames win fast", strips, 4, whole_map(anatomy),
             "At 55.0 mm a second the two monitors show the same finest detail, 0.2292 mm: the 4K panel's movement in one frame equals the QHD panel's pixel. Below this speed more pixels show more. Above it more frames do. It is a slow speed, about 11 seconds to cross the screen. The rule has named the right panel on every step: 0 wrong calls.",
             "At 55 millimetres a second the two screens are level. The smear on the 4K screen is now exactly as big as one dot on the other screen, 0.2292 millimetres. Slower than this, the screen with more dots is sharper. Faster than this, the screen with more pictures a second is sharper. And 55 millimetres a second is not fast: an object at that speed takes about 11 seconds to cross the screen. That simple rule has been right at every step so far, with 0 wrong calls.",
             "55.008 mm/s = 0.2292 x 240: tie at 0.2292 mm. 0 wrong calls.", ms=30_000),
        beat("only-frames-count", "Above 64 mm a second only frames count", strips, 6,
             frame("strip-q", "strip-d"),
             "From 64.2 mm a second both monitors are limited by movement, and their pixels no longer matter. The 4K panel smears 280 / 240 times as far, about 17% more, at every speed above this. At one screen width a second that is 2.448 mm against 2.098 mm.",
             "From 64.2 millimetres a second upwards, the size of the dots does not matter on either screen. Only the number of pictures a second counts. The 4K screen shows fewer, so it smears a moving object about 17 percent more. When something crosses the whole screen in one second, the smear is 2.448 millimetres on the 4K screen and 2.098 on the other.",
             "Above 64.18 mm/s: ratio 280/240 = 1.167. At 587.52 mm/s, 2.448 vs 2.098 mm."),
        beat("the-graphics-cards-bill", "The graphics card's bill", ["gpu"], 7, frame("gpu", "cable-dp", "dp-in"),
             "The 4K panel shows 8,294,400 pixels 240 times a second: 1,990,656,000 pixels a second, against 1,032,192,000 for the QHD panel. That is 1.93 times as many, at any speed. It is the same second the NvidiaDLSS twin follows, where 15 pixels in 16 are inferred and not rendered.",
             "The computer has to work out every dot of every picture. For the 4K screen that is 1.99 billion dots a second. For the other screen it is 1.03 billion, about half. That does not change with how fast things move. Another page in this collection, NvidiaDLSS, follows that same second and shows how a graphics card gets away with working out only one dot in sixteen.",
             "1,990,656,000 vs 1,032,192,000 px/s; 1.93x. See NvidiaDLSS."),
        beat("more-than-either-cable-carries", "More than either cable carries", ["cable-dp", "cable-hdmi", "dp-in", "hdmi-in", "receiver"], 8,
             frame("gpu", "cable-dp", "cable-hdmi", "receiver"),
             "An estimate, because Dell's timing table for the AW2725Q was not read. With standard reduced blanking the 240 Hz picture is 54.8 Gb/s at 8 bits a colour and 68.6 at 10. DisplayPort 1.4 carries 25.92 and HDMI 2.1 42.67, so neither carries it uncompressed. Dell lists Display Stream Compression on the DisplayPort input.",
             "One last sum, and it is an estimate, because this page could not read Dell's own table for this screen. The full picture, 240 times a second, comes to about 55 gigabits a second with ordinary colour and about 69 with finer colour. A DisplayPort cable carries about 26 and an HDMI cable about 43. So the picture has to be squeezed to fit, and unpacked inside the screen. Dell lists that squeezing on the DisplayPort socket.",
             "Est. 2,285 MHz: 54.8 / 68.6 Gb/s vs 25.92 (DP 1.4) and 42.67 (HDMI 2.1). DSC on DP (Dell)."),
    ]

    return Tour(
        id="aw2725q-tour",
        title="More pixels or more frames",
        intro=L(
            standard="A narrated walk through one pan on two monitors. Pause to explore; Resume tour brings the camera back.",
            novice="A guided walk through what happens when something moves across two screens of the same size, one with more dots and one that shows more pictures a second. Watch it play, or pause and click anything to look closer.",
            expert="Narrated max(pitch, v / Hz) on two panels.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: Anatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
