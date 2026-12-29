"""Two rooms, one deep and one short. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("deep-classroom", "Thirty pupils, nine and a half metres", "A school replaces a projector in a long classroom and expects the back row to read at last.",
         ["The screen alone will not do it. With the usual worksheet on it, five pupils of thirty can read. The last row needs capitals 41 mm high to read easily, and 28 mm at the limit.",
          "So the page has to change. Capitals of 41 mm leave room for about fifteen lines on this screen. A teacher who writes for that has every seat, and one who shows the paper version has the first row.",
          "Paying for more dots would be wasted here. A capital already has twenty of them on the smallest setting. Moving the last row two metres forward would do more, and it is free."],
         [item("size", "inch-86", 1, "The two rows at the back are what it buys."), item("content", "wall-page", 1, "About fifteen lines."), item("seats", "deep-room", 1, "As the room is."),
          item("light", "blinds", 1, "For those who read with effort."), item("source", "laptop", 1, "The teacher's own."), item("hanging", "fixed", 1, "Over the heads of the front rows.")],
         [("Seats that read a paper page easily", "5 of 30"), ("Capitals the last row needs", "41 mm"), ("Lines of that size on the screen", "about 15")]),
    case("small-meeting", "Eight people, four metres", "A firm wants the largest screen it can get for a meeting room that is four metres deep.",
         ["At four metres a capital has to be 17 mm high to read easily. A 55-inch screen does that with a page shown three times as large, which leaves 28% of it in view. The 86-inch screen does it at twice the size, with half of the page in view.",
          "If the meetings are about slides, both do the same: slides are made for walls, and nobody in this room is far away. The 55-inch screen then takes two fifths of the wall and needs no one to carry 87 kg.",
          "The large one is worth its $6,399.99 here only if people really work on full pages together, standing at it with pens."],
         [item("size", "inch-55", 1, "Enough to four metres."), item("content", "wall-page", 1, "Slides."), item("seats", "near-rows", 1, "Nobody beyond four metres."),
          item("light", "no-blinds", 1, "No window opposite."), item("source", "laptop", 1, "Whoever presents."), item("hanging", "fixed", 1, "A light screen on a plain wall mount.")],
         [("Capitals the last seat needs", "17 mm"), ("Wall it takes", "two fifths of the 86-inch"), ("What the larger one adds", "more of a full page")]),
]
