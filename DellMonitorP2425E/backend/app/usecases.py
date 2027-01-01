"""Two buyers: one who uses every extra line, and one who would look at black bars. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bookkeeper", "A bookkeeper with long tables", "Works in one spreadsheet all day and scrolls up and down in it.",
         ["The program's menus and the bar with the clock take 240 lines. On a flatter screen 42 rows are left, and on this one 48. A list of 300 rows is seven screens long and not eight.",
          "The gain is worth having because the letters stay at 100%. If this person needs them at 125%, they see 36 rows, and a larger monitor is the better way to spend the money.",
          "The laptop goes home every evening. One cable brings the picture and charges it, so there is nothing else to plug in the next morning."],
         [item("shape", "sixteen-ten", 1, "Six rows more, all day."), item("letters", "size-100", 1, "Where the gain is whole."), item("content", "tables", 1, "Every line is used."),
          item("cable", "one-usb-c", 1, "One plug in the evening."), item("hub", "hub-used", 1, "Mouse, keyboard and network stay on the desk.")],
         [("Rows in view", "48, not 42"), ("Lines for menus", "240 on either screen"), ("Black lines", "none")]),
    case("break-room", "A screen for a break room", "A shop wants a small monitor that shows training films and the news.",
         ["Everything shown here has the shape of a film. On this monitor it would be as large as on the flatter one, with 120 black lines around it. In fact it would be 9 mm narrower, because the glass is.",
          "No laptop is plugged in either, so the hub and the 90 W for charging would stand idle. This buyer should take the flatter and cheaper sister."],
         [item("shape", "sixteen-nine", 1, "The shape of a film."), item("letters", "size-100", 1, "Nobody reads tables here."), item("content", "films", 1, "Gains nothing from 1,200 lines."),
          item("cable", "separate", 1, "A small player with a picture cable."), item("hub", "hub-unused", 1, "Nothing to plug in.")],
         [("Black lines on this monitor", "120"), ("Black lines on the sister", "0"), ("Better choice", "the P2425H")]),
]
