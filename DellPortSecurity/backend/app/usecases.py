"""A school that is well served by lists, and an office that needs more. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("school", "A school with sockets in every corridor", "Pupils plug in game consoles and small Wi-Fi boxes, and nobody means any harm.",
         ["Here the trouble is the box somebody brings from home. It gives out wrong addresses, and half a floor stands still. With one name for each socket such a box isn't heard, and the log says where it is.",
          "Teachers' desks have a phone with a computer behind it, so those sockets get two names. In the story that was the difference between eight calls to the help desk and none. Sockets in the corridors are turned off, because "
          "on an empty list the first to speak is let in.",
          "Could a clever pupil copy an address? Yes, in a minute. The school knows it, and keeps grades and exams on a network that asks for a proof."],
         [item("limit", "one-name", 40, "Computers and printers."), item("limit", "two-names", 8, "Desks with a phone."), item("breach", "drop-and-log", 1, "Lessons go on."), item("memory", "sticky", 1, "Nothing changes during the year."),
          item("moving", "clear-by-hand", 1, "Seldom needed."), item("empty", "turn-off", 1, "The corridors."), item("identity", "address-only", 1, "Against accidents.")],
         [("Boxes from home", "not heard"), ("Against a copied address", "nothing")]),
    case("law-office", "A law office with visitors every day", "Strangers sit in the meeting rooms, and the files must not get out.",
         ["This office fears somebody who knows what they are doing. For such a person a list of addresses is no lock. The number is often on a sticker under the computer, and the log stays empty afterward.",
          "It should put its money and time into 802.1X, where each device proves who it is. That means a certificate on every laptop, something for phones and printers that can't show one, and two servers so that one may fail. Lists "
          "at the sockets may stay for printers and cameras as a second line.",
          "What it shouldn't do is switch on port security, see a clean log, and take it for safety."],
         [item("limit", "one-name", 6, "Printers and cameras only."), item("breach", "shut-the-port", 1, "For those six."), item("memory", "sticky", 1, "They never move."), item("moving", "clear-by-hand", 1, "When a printer moves."),
          item("empty", "turn-off", 1, "All unused sockets."), item("identity", "dot1x", 42, "Everything a person uses.")],
         [("Against a copied address", "a proof"), ("Price", "a proof on every device, and servers that always answer")]),
]
