"""Two buyers, one with a table that forgives and one with a table that doesn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("law-office", "A law office with a table for ten", "Clients in other cities say that they never catch what the two partners at the window say.",
         ["The partners' secretary brings the laptop and sits by the door, which is the first seat. From there the speakerphone lies 1.2 meters into the table, and the partners are 3 meters away from it.",
          "The office was about to buy a second device. It wrote a small sign for the middle seat in its place: \"laptop here\". Everybody is now within 2 meters. The wired model is right for this office, since nobody there would remember to charge anything."],
         [item("model", "wired", 1, "Works on any day."), item("seat", "seat-middle", 1, "This is the whole repair."), item("table", "long-ten", 1, "4.6 m."), item("plug", "usb-c", 1, "The secretary's laptop is new."),
          item("room", "soft", 1, "Bookshelves and carpet.")],
         [("Out of reach before", "2 of 10"), ("Out of reach after", "none"), ("Spent", "one sign")]),
    case("council-room", "A town council with a fixed computer", "The council's meeting room has fourteen seats and a computer built into the end wall.",
         ["This is the room in which a short cable is wrong. The computer can't change seats, so the speakerphone stays at the end of the table, and six of the fourteen seats are out of reach.",
          "The wireless model in the middle does better and still leaves the four corners out: the table is simply too long for one device. This buyer should look at a system for large rooms with several microphones, and use the money for "
          "two or three SP325s on the desks in the offices, where the cable never matters."],
         [item("model", "wireless", 1, "Only as a makeshift until there are several microphones."), item("seat", "seat-fixed", 1, "Built in."), item("table", "long-fourteen", 1, "6.4 m."), item("plug", "usb-a", 1, "The computer is old."),
          item("room", "bare", 1, "A fine old hall with an echo.")],
         [("Out of reach with the cable", "6 of 14"), ("Out of reach without it", "4 of 14")]),
]
