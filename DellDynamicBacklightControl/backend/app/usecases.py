"""Two people in front of the same screen. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("films-on-a-train", "Films on a long journey", "A traveler watches dark films on battery for hours, full screen.",
         ["This is what the control is for. In the film of this example the lamp can go to half, and half of the light is never made. Nothing white appears, so nothing moves, and the traveler never learns that the control exists.",
          "How many minutes that gives depends on the film and the laptop, and Dell states no figure. Notifications should be off for the journey: each small white box takes the lamp back to full while it is there."],
         [item("dell-switch", "dbc-on", 1, "Dell's advice, and right here."), item("picture", "dark-film", 1, "Nothing quite white in it."), item("panel", "one-lamp", 1, "The ordinary screen."),
          item("power-use", "lower-by-hand", 1, "In a dark train compartment it helps most of all.")],
         [("Lamp in this film", "50%"), ("Light never made", "50 of 100 parts")]),
    case("writer-at-night", "White text pages and a dark editor", "A programmer works at night with a dark editor on one half of the screen and white manuals on the other.",
         ["Here the control can do nothing useful. There is always white somewhere, so the lamp stays at full and nothing is saved. Each time the white page is covered, the lamp goes down, and each time it returns, the lamp comes up again. The "
          "programmer thinks that the screen is worn and wants to send it in.",
          "The screen is well. The control should be off, where the model lets one do that. On the XPS 13 9370 it is a setting in the BIOS. On some others it isn't there at all, and whoever works like this should ask before buying, or take a screen "
          "without a lamp."],
         [item("dell-switch", "dbc-off", 1, "Nothing to lose by it."), item("others", "only-one", 1, "Look at Intel's and Windows' switches too."), item("picture", "dark-with-white", 1, "The case that people complain about."),
          item("panel", "oled", 1, "For the next laptop.")],
         [("Saved with white on the screen", "nothing"), ("Is the screen broken", "no")]),
]
