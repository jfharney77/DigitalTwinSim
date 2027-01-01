"""Two buyers: one whose desk needs it, and one who should buy it differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("small-desk", "A small desk at home", "A bookkeeper works on an office PC, and has a laptop of their own and a tablet beside it.",
         ["The desk is 100 cm wide. Three keyboards of this size would need about 109 cm side by side. One needs 36, and the papers have somewhere to lie.",
          "Most of the day goes by on the PC, and the other two are used a few times. That is two or three moments a day when the key can be forgotten. This buyer makes a habit of "
          "looking up after the first word, so that a mistake costs a word and not a paragraph.",
          "The mouse stays with the PC. The laptop has its own pad and the tablet its own glass, so there is only one thing to change over."],
         [item("keyboards", "one-for-all", 1, "There is no room for more."), item("connections", "usb-receiver", 1, "The PC never moves."),
          item("connections", "bluetooth", 2, "Laptop and tablet."), item("habit", "look-up", 1, "One word astray at worst."), item("mouse", "own-pointers", 1, "One thing fewer to forget."),
          item("cells", "alkaline", 2, "In the box.")],
         [("Desk covered", "441 cm², not 1,324"), ("Changes a day", "two or three"), ("Price", "$49.99")]),
    case("support-desk", "A help desk with two chats", "Someone answers customers on a PC and colleagues on a laptop, all day long, turning from one to the other.",
         ["Here the eyes move many times an hour. If the key is forgotten even once in ten times, several lines a day land in the wrong chat. And it is the wrong chat, not a "
          "wrong table: a customer reads what was meant for a colleague, and no tidying up takes that back.",
          "There are only two computers, and the desk is wide. A second keyboard costs about as much as the first and takes the mistake away. This buyer should not share one "
          "keyboard between two conversations, however neat it looks."],
         [item("keyboards", "one-each", 2, "The hands go where the eyes go."), item("connections", "usb-receiver", 1, "The PC."), item("connections", "bluetooth", 1, "The laptop, with a keyboard of its own."),
          item("habit", "key-first", 1, "Not needed any more, and good to know."), item("mouse", "own-pointers", 1, "Each side has its own."), item("cells", "alkaline", 4, "Two for each keyboard.")],
         [("Desk covered", "883 cm²"), ("Lines in the wrong chat", "none"), ("Price", "about $100 for two")]),
]
