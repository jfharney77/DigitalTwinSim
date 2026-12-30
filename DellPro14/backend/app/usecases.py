"""Two owners of the same laptop. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("shared-desks", "4,000 laptops at shared desks", "A company where every desk has a dock and nobody has a desk of their own.",
         ["A laptop here is plugged in on arrival, unplugged for a meeting, plugged in at another desk and unplugged again to go home. That is the life that wears out a port, and with 4,000 "
          "machines the service desk sees it often.",
          "For each worn port the technician undoes 34 screws, or 30 with the heat sink left on, and replaces one module. With soldered ports it would be 31 screws and a new system board. The work is "
          "the same, so the whole gain is the board. This twin has no price for either part, so ask Dell for both and multiply by last year's port repairs.",
          "Keep a list of the BIOS settings. The battery comes out in every one of these repairs, and the settings go with it."],
         [item("charging", "dock-charging", 1, "One cable at every desk."), item("service", "onsite", 1, "The module is a technician's part."),
          item("processor", "core-ultra", 1, "The board this twin's counts are for."), item("battery-size", "wh45", 1, "Always near a socket."),
          item("reader", "no-reader", 1, "Keeps to one removal order for the whole fleet.")],
         [("Screws for each repair", "34, or 30"), ("Thrown away", "one module"), ("Compared with soldered ports", "a board kept every time")]),
    case("one-laptop", "One laptop, out of warranty", "A bookkeeper who works from home and pays for repairs out of their own pocket.",
         ["For one owner the module changes less than it seems. The part is small, but Dell keeps it for technicians, and a full teardown is paid by the hour whatever is replaced at the end of it.",
          "The better plan is not to wear the port out. Charge through the round power socket and leave one USB-C port for the dock and the other for everything else. If one of them "
          "does wear out, the second still charges and still drives a screen, so the repair can wait or be skipped.",
          "Someone who buys this laptop only for the replaceable port, and will never have it repaired, is paying attention to the wrong line of the data sheet."],
         [item("charging", "barrel-charger", 1, "Takes the daily plugging away from the USB-C ports."), item("service", "no-cover", 1, "Labour is the bill."),
          item("memory-size", "one-module", 1, "Can be changed at home."), item("battery-size", "wh55", 1, "Can be changed at home, with the BIOS settings noted first.")],
         [("Screws for a port repair", "34, by a technician"), ("Screws for a new battery", "14, by the owner"), ("Ports left if one fails", "one")]),
]
