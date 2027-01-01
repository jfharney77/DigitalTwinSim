"""Two buyers: one for whom the bow is enough, and one whose lines are too fine. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("tutor", "A tutor with a sheet of sums", "Somebody teaches mathematics to one child at a time, over video.",
         ["The child has to see how a sum is written down, line by line. The sheet lies on the desk, the hand writes, and nothing shakes. The figures are large, several millimeters high, so even at the "
          "far edge, with 3 points to the millimeter, each has a dozen points or more.",
          "The tutor's face matters too, for a child of eight. So the camera goes up for the talking and down for the writing, and the laptop's own camera shows the face meanwhile. Setting the corners "
          "is worth it only if the sheet stays where it is. This tutor tapes it down."],
         [item("direction", "tipped", 1, "For the writing."), item("straightening", "four-corners", 1, "The sheet is taped down."), item("closeness", "move-closer", 1, "Before the lesson begins."),
          item("second-eye", "laptop-camera", 1, "For the face."), item("model", "pro-5", 1, "Large figures don't need more."), item("cable", "tie-it", 1, "So that the corners stay right.")],
         [("Points on a figure 4 mm wide, far edge", "about 12"), ("The child sees", "the sum, and the tutor in turn"), ("Price", "$119.99")]),
    case("architect", "An architect with a fine drawing", "Plans on double sheets, with thin lines and dimensions in small print.",
         ["A double sheet is 420 mm wide. If it fills 35% of the picture, there are about 4 points to the millimeter in front and 2 at the back. A small letter in 6-point print then has fewer than five points "
          "across even at the near edge. The program will show the whole plan straight and large, and nobody will be able to read a number on it.",
          "The plan exists as a file. Sharing the file on the screen is sharper than any camera and costs nothing. This buyer should do that, and use the bow only for a quick sketch by hand."],
         [item("direction", "tipped", 1, "For sketches, not for plans."), item("straightening", "as-it-is", 1, "Good enough for a sketch."), item("closeness", "send-the-file", 1, "The plan itself."),
          item("second-eye", "no-second", 1, "Not needed."), item("model", "pro-5", 1, "More points would still not reach 6-point print at the far edge."), item("cable", "leave-it", 1, "Nothing depends on it.")],
         [("6-point print at the near edge", "about 5 points, not enough"), ("Better way", "share the file")]),
]
