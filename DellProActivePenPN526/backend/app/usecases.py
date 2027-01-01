"""Two buyers, one with a mixed room and one with a uniform office. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("school-room", "A school room with two kinds of laptop", "A school has 20 Chromebooks and 10 Windows laptops in one room, and the pens lie in a box by the door.",
         ["Children take whatever pen is on top. With pens for one kind, some of them would hold a pen that does nothing, and the lesson would start with a hunt for the right one. A PN526 writes on "
          "all thirty, provided each laptop has a screen made for a pen.",
          "Thirty pens cost about $1,200. The ten Windows machines listen for MPP, but the pens go round, so nobody can say which battery will be empty after eight months and which after "
          "twelve. The school changes all thirty batteries every summer and keeps ten more in the drawer."],
         [item("pen", "pn526", 30, "Every pen has to work on every laptop."), item("screens", "usi-screens", 20, "The Chromebooks."), item("screens", "mpp-screens", 10, "The Windows laptops."),
          item("batteries", "spare-drawer", 40, "Thirty each summer and ten in reserve."), item("tips", "more-tips", 1, "Children press hard."),
          item("buttons", "buttons-default", 30, "Dell's settings program does not work with this pen on either kind."), item("sharing", "shared-pens", 1, "One box by the door.")],
         [("Laptops the pen writes on", "30 of 30"), ("Pens", "about $1,200"), ("With an AES pen instead", "0 of 30")]),
    case("design-office", "A design office with one model of laptop", "An office has 30 laptops, all of the same model, and all listen for AES.",
         ["Here the five kinds buy nothing. Four of them would never be used. Any pen that knows AES writes on all thirty, so the office should choose by how the pen feels in the hand, by its buttons and "
          "by its price.",
          "The question comes back on the day the office buys another model. Before ordering, somebody should look up which kind of signal the new screen listens for. That one line in a data sheet decides "
          "whether the thirty pens in use still have a purpose."],
         [item("pen", "one-kind", 30, "All screens are alike."), item("screens", "aes-screens", 30, "One model for everybody."), item("batteries", "as-they-fail", 30, "Each person knows their own pen."),
          item("tips", "more-tips", 2, "They draw all day."), item("buttons", "buttons-own", 30, "Set in Dell's program for drawing."), item("sharing", "own-pen", 30, "One pen to a person.")],
         [("Laptops the pen writes on", "30 of 30"), ("Kinds of signal in use", "1"), ("Gain from a PN526", "none until the next model")]),
]
