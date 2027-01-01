"""The webcam's picture, the piece cut out of it, and the frame that is sent.

A square is 128 by 72 points in the picture and in the frame, drawn at the same
size, so the two can be compared by eye. Yellow came through the lens, orange is
filled in, dark was cut away.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import CALL_COLS, CALL_ROWS, COLS, ROWS
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("you", "person", "You", (2, 2, 12, 12), dict(
        novice="The person in front of the camera. Drawn here, not a part of it.", standard="The person being filmed. Drawn here, not a part.", expert="Subject.")),
    _r("lens", "camera", "Lens", (2, 18.8, 12, 12), dict(
        novice="The glass that throws the picture onto the chip behind it. It focuses by itself. It does not turn, and it does not zoom.",
        standard="A multi-element f/2.0 lens with autofocus. It neither turns nor zooms. A magnetic cap closes it.", expert="f/2.0, AF, no optical zoom.")),
    _r("sensor", "sensor", "The camera's picture, 2,560 × 1,440", (18, 2, 41.2, 28.8), dict(
        novice="The chip that turns light into a picture. Every square stands for 9,216 points. Yellow squares are the piece that is used. Dark ones are cut away.",
        standard="The picture from the Sony sensor, 20 by 20 squares of 128 × 72 points. Yellow is the piece in use, dark is cut away.",
        expert="1440p capture, 128 × 72 points a cell."), grid=[COLS, ROWS]),
    _r("frame", "pixels", "The sent frame, 1,920 × 1,080", (66.8, 2, 31.2, 23.2), dict(
        novice="What the others on the call get. A square is as many pixels as on the left. Yellow ones came through the lens. Orange ones were filled in from the squares around "
               "them.",
        standard="One Full HD frame, 15 by 15 squares of 128 × 72 pixels. Yellow is backed by a point from the lens, orange is filled in. In truth the two are mixed much more "
                 "finely.",
        expert="1080p output. Orange: interpolated share."), grid=[CALL_COLS, CALL_ROWS]),
    _r("zoom", "control", "Zoom", (2, 35.5, 12, 10), dict(
        novice="How close the picture comes. The camera sets it when it follows you, and you can set it yourself in Dell's program. The bar is full at 4.",
        standard="The zoom, from 1 to 4 times. Set by the framing or by hand in Dell Display and Peripheral Manager. The bar is full at 4.",
        expert="Digital zoom, 1 to 4×."), gauge="right"),
    _r("cut", "sample", "The piece that is cut out", (18, 35.5, 41.2, 10), dict(
        novice="The rectangle that is kept, counted in points. The further you zoom, the smaller it gets, in both directions at once.",
        standard="The rectangle that is kept. Twice the zoom halves both sides, so a quarter of the points is left.", expert="Crop window, area falls with z².")),
    _r("resizer", "scaler", "Making it fit", (66.8, 35.5, 31.2, 10), dict(
        novice="The last step before sending. A cut that is too large is made smaller. One that is too small is blown up, and the gaps are filled with colors from next door.",
        standard="Scales the cut to the size of the frame. Too large, and points are merged. Too small, and pixels are worked out from their neighbors. It may happen in the "
                 "camera or in the call program.",
        expert="Scaler: down, 1:1 or up. Location not published.")),
    _r("microphone", "audio", "Microphone", (2, 49.5, 17, 6.5), dict(
        novice="It picks up your voice and holds back noise from the room. You have to switch it on in Dell's program first.",
        standard="A noise-reducing microphone. It is off until it is enabled in Dell's software.", expert="NR mic, disabled by default.")),
    _r("light", "status", "Status light", (21.75, 49.5, 17, 6.5), dict(
        novice="A small light that is on while the camera is filming.", standard="Lit while the camera is in use.", expert="Activity LED.")),
    _r("clip", "mount", "Clip and tripod thread", (41.5, 49.5, 17, 6.5), dict(
        novice="Holds the camera on top of a screen. You tilt it by hand. There is also a screw thread for a tripod.",
        standard="Integrated clip with tilt by hand, and a tripod thread.", expert="Clip, manual tilt, tripod mount.")),
    _r("cable", "usb", "USB cable, 1.5 m", (61.25, 49.5, 17, 6.5), dict(
        novice="The one cable, to an ordinary USB socket. It is too slow for the large picture at 60 a second, so that comes at 30.",
        standard="USB-A, version 2.0 is enough. It limits the full picture to 30 frames a second.", expert="USB 2.0, 1440p30 or 1080p60.")),
    _r("software", "software", "Dell's program", (81, 49.5, 17, 6.5), dict(
        novice="A free program for your computer. This is where you turn the framing on or off and choose the zoom.",
        standard="Dell Display and Peripheral Manager, for Windows and macOS. Framing, zoom, field of view and presets are set here.", expert="DDPM, settings stay on the device.")),
]

ANATOMY = IdeaAnatomy(
    id="wb5023", name="Dell Pro Webcam WB5023", tagline="A webcam that follows your face without moving",
    height=58, left_caption="In front of the camera", right_caption="What the call gets",
    kind_labels={"person": "the person, not a part", "camera": "lens", "sensor": "the picture", "pixels": "the frame that is sent", "control": "zoom", "sample": "the cut",
                 "scaler": "resizing", "audio": "microphone", "status": "light", "mount": "clip", "usb": "cable", "software": "program"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a webcam that sits on top of a screen. When you move, it keeps you in the middle, although nothing in it turns. It takes a large picture and sends only the "
               "part with you in it. A video call needs fewer pixels than the camera sees, so at first nothing is lost. You can come 1.33 times closer and every pixel is still "
               "real. After that the software has to make pixels up. At the full zoom of 4, only one in nine came through the lens.",
        plain="A webcam that keeps you in the middle by cutting a piece out of a larger picture. Up to 1.33 times zoom nothing is lost on a normal call. At 4 times, eight "
              "pixels in nine are filled in by software.",
        standard="The Dell Pro Webcam WB5023 has no motor. It follows a face by cutting a smaller rectangle out of its 2,560 × 1,440 picture. A Full HD call needs 1,920 × 1,080, so up "
                 "to 1.33 times zoom every pixel sent is a real one. Past that the rest is worked out from neighbors. At the full 4 times, one pixel in nine came from the lens.",
        technical="Digital framing by crop from a 1440p capture. On a 1080p call the crop is oversampled up to 1.25×, 1:1 at 1.33× and upscaled beyond: 44% native at 2×, 11% at 4×. "
                  "A 1440p call has no headroom at all.",
        expert="Crop-based framing, 1440p in. Lossless to 1.33× at 1080p out, 11% native at 4×."),
    stats=[Stat(label="Largest picture", value="2,560 × 1,440 at 30 a second"), Stat(label="At 60 a second", value="1,920 × 1,080"), Stat(label="Zoom", value="digital, up to 4 times"),
           Stat(label="Free on a Full HD call", value="up to 1.33 times"), Stat(label="Field of view", value="78 or 65 degrees"), Stat(label="Follows a face", value="within 2 m"),
           Stat(label="Price", value="$119.99")],
)
