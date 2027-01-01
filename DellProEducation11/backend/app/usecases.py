"""Two buyers on either side of the screwdriver. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("repair-club", "A district with a repair club", "Two thousand laptops, a workbench, and pupils who like taking things apart.",
         ["For them the easy repair is worth money. A keyboard is nine screws that can't be lost and one cable, so a pupil with a grown-up beside them can do it between two lessons.",
          "Thirty keyboards are 270 turns of the screwdriver and nothing on the floor. If the keyboard sat under the main board it would be 690, with 300 loose screws.",
          "Two things to settle before buying. Dell's manual files the keyboard with the technician's parts, so ask what a home repair does to the warranty. And ask for the price of a "
          "single keyboard, which no page read gives."],
         [item("who-repairs", "own-club", 1, "After asking Dell."), item("shape", "two-in-one", 2000, "The version the screw count is for."), item("battery-size", "battery-55", 2000, "Full days."),
          item("spares", "spare-keyboards", 100, "A drawer full, to begin with."), item("second-camera", "no-rear-camera", 2000, "One thing fewer."), item("damage-cover", "without-accident", 2000, "They mend their own.")],
         [("Thirty keyboards", "270 screws, none loose"), ("If they sat under the board", "690 screws, 300 loose")]),
    case("small-school", "A small school with nobody to hold a screwdriver", "Sixty laptops and one teacher who looks after them on Fridays.",
         ["An easy repair is worth nothing if nobody does it. This school needs somebody to come, and the basic warranty is by post: the laptop goes away and the pupil goes without.",
          "The money belongs in repair on site and in accident cover. This school should compare laptops by that price, and give the clever keyboard no weight."],
         [item("who-repairs", "on-site", 60, "Someone comes."), item("shape", "clamshell", 60, "The cheaper one."), item("battery-size", "battery-45", 60, "There are sockets."),
          item("damage-cover", "with-accident", 60, "Juice included."), item("spares", "no-spares", 1, "Nobody would fit them.")],
         [("Repairs done at school", "none"), ("What to compare", "the price of on-site cover")]),
]
