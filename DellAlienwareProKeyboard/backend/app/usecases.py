"""One person who bought it for the glow, and one who would turn it off. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("evening-player", "A player who wants the glow", "Plays about 40 hours a week, most of it after dark.",
         ["Forty hours at half brightness take 55.6% of a charge. If it goes on the cable every Sunday night, it is never empty, and two or three hours are enough to fill it.",
          "Full brightness would need two charges a week. A better idea is to let the lights go out when nobody is typing. If that is half of the time, a charge lasts 132 hours, which is three weeks.",
          "Almost all of the electricity goes into light, and for this person that is fine. The light is what they bought."],
         [item("lights", "lights-half", 1, "Bright enough after dark."), item("timeout", "lights-out", 1, "Costs nothing that anyone sees."), item("connection", "radio-24", 1, "For games."),
          item("charging", "weekly", 1, "Sunday night."), item("kind", "glowing", 1, "The reason for buying it.")],
         [("One charge", "72 hours lit all the time"), ("With lights out half of the time", "132 hours"), ("Used in a week", "55.6%, or 30.3%")]),
    case("writer", "A writer who works by day", "Types 40 hours a week at a window and forgets to charge things.",
         ["In daylight the lamps can hardly be seen. With them off, a charge lasts 798 hours, or almost 20 weeks of work. Over Bluetooth it is 1,800 hours, or 45 weeks.",
          "But then this person has paid for a lamp under every key and for a radio that is faster than any typist. An office keyboard does the same work for years on two small cells. This one is worth it only if they love "
          "the feel of its keys."],
         [item("lights", "lights-off", 1, "Can't be seen by day."), item("timeout", "lights-out", 1, "Makes no difference with the lights off."), item("connection", "bluetooth", 1, "Fast enough for typing."),
          item("charging", "monthly", 1, "Or three times a year."), item("kind", "plain-office", 1, "The better buy.")],
         [("One charge without lights", "798 hours"), ("Over Bluetooth", "1,800 hours"), ("Better choice", "an office keyboard")]),
]
