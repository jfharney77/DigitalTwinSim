"""Two buyers on either side of 1.33. Illustrative, not quotes."""

from __future__ import annotations

from fractions import Fraction

from twinkit.oneidea import case, item

from .engine import split
from .facts import CALL, FREE_ZOOM, PICTURE

_made = 100 * split(Fraction(5, 4), PICTURE)[1] / (PICTURE[0] * PICTURE[1])

USE_CASES = [
    case("teacher", "A teacher who moves about", "Lessons over video from a desk at home, on Full HD calls.",
         ["She stands up, shows a book, sits down again. The camera follows a few seconds late, at a zoom of 1.2 or so. On a Full HD call that is inside the free 1.33, so her pupils "
          "see her in the middle and lose nothing.",
          "She should stay within two meters. If she wants to look larger than that, she should pull the camera closer on its cable. Zooming in on herself would only blow up the same points."],
         [item("size", "full-hd", 1, "What her school's calls send."), item("framing", "auto", 1, "She moves, the clip does not."), item("view", "wide", 1, "Leaves the zoom unused for the framing."),
          item("light", "lamp", 1, "Helps it find her face."), item("mounting", "on-screen", 1, "A meter away."), item("model", "wb5023", 1, "Enough for this.")],
         [("Zoom she gets for free", f"{float(FREE_ZOOM):.2f} times"), ("Made up at 1.25 times", f"{split(Fraction(5, 4), CALL)[1]} pixels")]),
    case("recorder", "Someone who records at full size", "He makes training films at 2,560 × 1,440 and cuts them later.",
         ["He bought the camera for its large picture and records all of it. That leaves nothing over. The first time the framing closes in to 1.25 times, "
          f"{_made:.0f}% of every frame is filled in.",
          "He should turn the framing off, put the camera on a tripod and set the distance once. If he wants to be followed at this size, he needs a camera with more points than he "
          "records, and this is not the one."],
         [item("size", "two-k", 1, "All of the picture."), item("framing", "no-zoom", 1, "Any zoom costs real pixels."), item("view", "wide", 1, "The full picture."),
          item("light", "hdr", 1, "There is a window behind him."), item("mounting", "on-tripod", 1, "Distance is his zoom."), item("model", "four-k", 1, "Worth pricing before he buys.")],
         [("Zoom he gets for free", "none"), ("Made up at 1.25 times", f"{_made:.0f}%")]),
]
