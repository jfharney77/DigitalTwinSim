"""One buyer for whom a program is enough, and one who should pay for the card. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("small-server", "A school's file server", "A school has one server, two drives and nobody who works on it every day.",
         ["Two NVMe drives as a mirror, and no card. If a drive dies in the holidays, the other carries on until someone comes back.",
          "The setting stays as delivered, and with NVMe drives it can't be changed anyway. When the power fails during a lesson, the last document may be missing, but no program was told that "
          "it was saved.",
          "One thing has to be written into the calendar: the check. After a power cut the two drives may differ, and the server gives no sign of it."],
         [item("controller", "s160", 1, "No card to buy."), item("done", "after-drives", 1, "As delivered."), item("drives", "two-nvme", 1, "One pair."), item("level", "raid-1", 1, "One copy is enough."),
          item("power", "no-ups", 1, "Not needed for this setting."), item("check-plan", "monthly", 1, "The only regular work.")],
         [("Called done and lost in a power cut", "none"), ("Cards bought", "0")]),
    case("order-desk", "An order desk that writes all day", "A mail-order firm takes orders on a server with SATA drives, and saving has become slow.",
         ["The early \"done\" would help, and it is only a setting. But with 50 orders waiting in memory a power cut would take all 50, and the customers would have their confirmations already.",
          "So a battery supply has to be bought with it. By then most of the money saved on the card is spent, and the server still does the copying itself.",
          "This buyer should price the server with a PERC card. The card keeps its own memory through a power cut, and nobody has to remember why the battery supply must never be unplugged."],
         [item("controller", "perc-card", 1, "Says \"done\" early and keeps its word."), item("done", "after-memory", 1, "The card's own memory."), item("drives", "two-sata", 1, "The drives they have."),
          item("level", "raid-1", 1, "As before."), item("power", "ups", 1, "Still wise for the server as a whole."), item("check-plan", "monthly", 1, "A card needs it too.")],
         [("At risk with the S160's early \"done\"", "up to 50 orders in the example"), ("At risk with the card", "none")]),
]
