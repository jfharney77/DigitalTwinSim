"""The narrated tour of the Dell Pro 7 Webcam — pure data.

Six beats along the light path, pinned to the default call (2160p60 through
a sunset). The signature beat is ``frame-time-caps-the-light``: its
``trace_cursor`` is the minute the 2160p60 picture first falls below SNR 20
with the exposure already at its 16.7 ms limit (AST-checked purity in
``tests/test_tour.py``).

Layers:

    0  the room, the face, USB and the computer
    1  the lens, microphones and Windows Hello
    2  the sensor and the image processor
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import CamAnatomy

SIGNATURE_STEP_ID = "frame-time-caps-the-light"

_OUTSIDE, _OPTICS, _SILICON = 0, 1, 2

PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def layer_map(anatomy: CamAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for r in anatomy.regions:
        if r.kind in {"sensor", "processor"}:
            layers[r.id] = _SILICON
        elif r.kind in {"optics", "audio", "security"}:
            layers[r.id] = _OPTICS
        else:
            layers[r.id] = _OUTSIDE
    return layers


def build_tour(anatomy: CamAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="light-path",
            title="Light, a face, a lens, a sensor",
            script=L(
                novice=(
                    "This is the Dell Pro 7 Webcam and the call around it, laid out in the order light "
                    "travels. Light from the room falls on a face, a little of it bounces back into the "
                    "lens, and the sensor counts it. Everything the picture shows is made from that light."
                ),
                standard=(
                    "The Pro 7 Webcam 4K (WB726) along the light path: room light on a face, a quarter "
                    "of it reflected into an f/2.0 lens, onto a Sony STARVIS sensor, through the image "
                    "processor and USB-C to the computer."
                ),
                expert="WB726 light path: E → ρ → f/2.0 → STARVIS → ISP → USB-C.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-room-at-four-hundred",
            title="The call starts at 400 lux",
            script=L(
                novice=(
                    "The call starts in a sunlit room. The lens lets only a small part of the light "
                    "through to the sensor: about one and a half percent of what lands on the face. "
                    "In 4K at 60 frames a second each frame still catches enough for a clean picture."
                ),
                standard=(
                    "Minute 0, 400 lux on the face. The lens delivers ρT/4N², about 1.4% of it, to the "
                    "sensor. At 2160p60 each output pixel collects 564 electrons in 16.7 ms: SNR 23.7, "
                    "and the exposure is already at the frame time."
                ),
                expert="400 lx, 2160p60: n 564 e-, SNR 23.7, t = 16.7 ms.",
            ),
            camera=frame("room", "face", "lens"),
            region_ids=["room", "face", "lens"],
            layer_reveal=_OPTICS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The frame time caps the light",
            script=L(
                novice=(
                    "Seven minutes in, the room has dimmed a little, and the 4K picture drops below a "
                    "clarity score of 20. The camera would like to collect light for longer, but at 60 "
                    "frames a second it cannot: each frame lasts only 16.7 thousandths of a second. So "
                    "it turns the brightness up, which brightens the grain too. Fewer frames a second, "
                    "or pooling several pixels into one, would help; more brightness does not."
                ),
                standard=(
                    "Minute 7: 273 lux, and 2160p60 falls to SNR 19.5 with 385 electrons per output "
                    "pixel. The exposure is at its 16.7 ms limit, so auto exposure adds gain, which "
                    "lifts noise with the signal. At this lux 2160p30 would give 27.7 and 1080p30 55.3: "
                    "only light, frame rate or sensor pixels per output pixel buy SNR."
                ),
                expert="Min 7, 273 lx: 2160p60 SNR 19.5, t at 1/60. 2160p30 27.7, 1080p30 55.3.",
            ),
            camera=frame("lens", "sensor", "isp"),
            region_ids=["sensor", "isp"],
            layer_reveal=_SILICON,
            trace_cursor=7,
            duration_ms=34_000,
        ),
        TourStep(
            id="more-noise-than-detail",
            title="Below SNR 10",
            script=L(
                novice=(
                    "Half an hour in, the room is dim. The 4K picture's score falls below 10, which "
                    "looks grainy on screen. Switching to Full HD at 30 frames a second here would make "
                    "it about three times cleaner, in the same light."
                ),
                standard=(
                    "Minute 31, 73 lux: 2160p60 drops just under SNR 10 (9.98). A minute earlier, at 77 lux, it was "
                    "10.3, and 1080p30 at the same lux gives 29.3, about 2.85×: twice the exposure "
                    "(√2) and four sensor pixels per output pixel (about 2)."
                ),
                expert="Min 31, 73 lx: SNR 9.98. At 77 lx 1080p30/2160p60 = 2.85× (√2 · ~2).",
            ),
            camera=frame("room", "sensor", "isp", "host"),
            region_ids=["room", "sensor", "isp", "host"],
            layer_reveal=_SILICON,
            trace_cursor=31,
            duration_ms=26_000,
        ),
        TourStep(
            id="hdr-is-not-light",
            title="HDR and gain add no photons",
            script=L(
                novice=(
                    "Two settings sound like they should help and do not. Turning the brightness up "
                    "makes the grain brighter too. HDR takes two pictures inside one frame to handle a "
                    "bright window, so the face gets less time to collect light, not more."
                ),
                standard=(
                    "Gain multiplies signal and noise alike. DOL-HDR puts two exposures inside one frame "
                    "time; with the twin's assumed half-frame long exposure it costs about √2 on a face "
                    "in a dark room: the hdr-on scenario ends at SNR 2.8 against 4.2."
                ),
                expert="Gain: SNR unchanged. DOL-HDR long at ½ frame (assumed): end SNR 2.8 vs 4.2.",
            ),
            camera=frame("isp", "mic", "hello"),
            region_ids=["isp"],
            layer_reveal=_SILICON,
            trace_cursor=45,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-call-ends",
            title="The call ends at 15 lux",
            script=L(
                novice=(
                    "At the end of the call only 15 lux reaches the face and the 4K picture scores 4.2. "
                    "A lamp would fix it. Without one, the camera has to give up pixels to keep the "
                    "picture clean. The sensor numbers are the twin's guesses; the ratios are not."
                ),
                standard=(
                    "Minute 60, 15 lux: 2160p60 ends at SNR 4.2. A 200-lux lamp keeps it at 17.3; without "
                    "one only HD at 30 fps holds 15. The thresholds move with the unpublished sensor "
                    "figures; the √2 per halved frame rate and the gain from pooled pixels do not."
                ),
                expert="Min 60, 15 lx: SNR 4.2. Lamp 17.3. Only 720p30 ≥ 15. Ratios exact; lux illustrative.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=60,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="pro-7-webcam-tour",
        title="Photons per pixel, one call through a sunset",
        intro=L(
            novice=(
                "A guided walk through one evening call, narrated beat by beat. Watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard="A narrated walk through one call. Pause to explore; Resume tour brings the camera back.",
            expert="Narrated call. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: CamAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402

TOUR_RESPONSE = build_response(ANATOMY)
