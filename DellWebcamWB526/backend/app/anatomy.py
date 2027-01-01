"""The WB526 and the call around it, drawn as blocks.

On the left is the camera and the two things it can look at. On the right are the
picture it takes, the picture that is sent, and two bars that count the points.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("camera", "camera", "Webcam on the monitor", (2, 2, 34, 9), dict(
        novice="A camera about the size of a matchbox on the top edge of the monitor. It has one lens, so it films whatever that lens is pointed at and nothing else.",
        standard="The Dell Pro 5 Webcam 2K. One lens and one sensor of 2,560 by 1,440 points. A bump against its stiff cable can shift the picture.",
        expert="WB526, single fixed lens, QHD output, captive USB-C cable.")),
    _r("person", "subject", "You", (2, 16.5, 15.5, 20), dict(
        novice="The person in the call, sitting in front of the monitor. The camera sees you while it is level.",
        standard="Whoever is speaking. In view while the camera is level, and out of view while it looks at the desk.",
        expert="Presenter. In frame at 0° tilt only.")),
    _r("paper", "subject", "Paper on the desk", (20.5, 16.5, 15.5, 20), dict(
        novice="A sheet of paper lying flat in front of the monitor. It doesn't have to be held up, so it doesn't shake.",
        standard="An A4 sheet lying across on the desk, close in size to an American letter sheet. The camera sees it at a slant.",
        expert="A4 landscape, 297 × 210 mm, oblique view.")),
    _r("tilt", "dial", "How far the camera is tipped", (2, 41, 34, 12), dict(
        novice="Not a part. The bar shows how far forward the camera is tipped, from level to straight down.",
        standard="Drawn here, not a part: the tilt, from level to 90 degrees. Document View needs about 60.",
        expert="Tilt, 0 to 90°. Document View from 60°."), gauge="right"),
    _r("camera-sees", "picture", "What the camera sees", (42, 2, 26, 21), dict(
        novice="The picture as it comes from the lens, drawn in squares. Blue is you, yellow is the paper, and dark is anything else.",
        standard="The picture from the sensor. Blue squares are you, yellow ones the paper, dark ones the desk and the room.",
        expert="Raw frame, 200 squares: blue presenter, yellow document."), grid=[20, 10]),
    _r("others-see", "picture", "What the others see", (72, 2, 26, 21), dict(
        novice="The picture the others in the call get. Orange squares are paper too, but the camera had so little of it there that the program had to fill in at least every second point.",
        standard="The picture that is sent. Orange marks the part of the sheet where each measured point is stretched over two or more, so it is large and blurred.",
        expert="Outgoing frame. Orange: horizontal upsampling of 2× or more."), grid=[20, 10]),
    _r("software", "software", "Dell's program on the PC", (42, 28, 56, 8), dict(
        novice="A program that runs on your computer. You put four dots on the corners of the sheet, and it stretches the picture until the sheet has square corners.",
        standard="Dell Display and Peripheral Manager. It takes a picture, lets you set four dots on the corners, and corrects the slant from then on.",
        expert="DDPM: four-point perspective correction, set by hand.")),
    _r("measured", "count", "Points of the sheet that the camera has", (42, 40, 56, 6), dict(
        novice="Not a part. It counts the points of the camera's picture that fell on the paper. No program can add to it afterwards.",
        standard="Drawn here, not a part: how many of the camera's 3.7 million points are on the sheet.",
        expert="Measured pixels on the document."), gauge="right"),
    _r("sent", "count", "Points of the sheet that are sent", (42, 48, 56, 6), dict(
        novice="Not a part. It counts the points the others get for the same paper. If this bar is longer than the one above, the program has filled in the difference.",
        standard="Drawn here, not a part: how many points of the sent picture show the sheet. Whatever is longer than the bar above has been filled in.",
        expert="Output pixels on the document. The surplus is interpolated."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="wb526", name="Dell Pro 5 Webcam 2K WB526", tagline="A webcam that can bow to the paper on your desk",
    height=56, left_caption="Your desk", right_caption="Blue: you. Yellow: the paper. Orange: paper, stretched and blurred",
    kind_labels={"camera": "the webcam", "subject": "what it can look at", "dial": "its position", "picture": "pictures, drawn in squares", "software": "the program", "count": "counts, not parts"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="In a video call it is hard to show a sheet of paper. Held up, it shakes. This webcam can be tipped forward to look at the desk, where the paper lies still. It sees the sheet at a "
               "slant, so a program pulls the corners apart until it looks straight. Two things are good to know. While the camera looks at the paper it can't look at you. And pulling the picture "
               "straight makes the far edge larger, not clearer, because the camera saw very little of it.",
        plain="A webcam that can be tipped down to show a sheet of paper on the desk. A program makes the slanted sheet look straight. The far edge becomes larger but not sharper, and you are out "
              "of the picture meanwhile.",
        standard="The WB526 sits on the monitor and can be tipped forward by 60 degrees or more, so that it looks at the desk. You mark the corners of the sheet, and Dell's program pulls it "
                 "straight. The straight sheet is sent with 2.95 million points where the camera measured 1.29, so the far edge is larger and no sharper. And with one lens, you are gone meanwhile.",
        technical="60° tilt, 2560 × 1440 at 30 fps, four-point perspective correction in DDPM. The document holds 1.29 Mpx at the sensor and 2.95 on the wire, with 6 px/mm at the near edge and 3 "
                  "at the far one.",
        expert="WB526 Document View: perspective warp without added detail; single lens, so presenter or document."),
    stats=[Stat(label="Picture", value="2,560 × 1,440, 30 a second"), Stat(label="View", value="65 or 78 degrees"), Stat(label="Tilt", value="up to 90 degrees, 60 for paper"),
           Stat(label="Sign-in", value="Windows, by your face"), Stat(label="Cable", value="fixed, USB-C"), Stat(label="Price", value="$119.99")],
)
