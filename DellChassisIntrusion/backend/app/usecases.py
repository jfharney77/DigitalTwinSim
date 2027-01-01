"""One server where the switch matters and one row where it hardly does. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("shop-counter", "A server under the counter of a shop", "A chain has one server in each of 60 shops. Cleaners, fitters and temporary staff walk past them every day.",
         ["Nobody watches these servers, and pulling a plug under a counter surprises nobody. So the line \"open while the power is off\" is the one the head office wants to see. It arrives when the server is plugged in again, and it says nothing about "
          "who it was or what was done.",
          "The servers are eight years old. When the head office looked, 41 of the 60 had a line about the coin cell in their log, marked as information. For those shops the watch had worked only while the plug was in. Now each server gets a new cell "
          "every fourth year, on the day the tills are serviced and the shop is closed anyway."],
         [item("cell-plan", "on-a-date", 60, "On the day the tills are serviced."), item("messages", "send-cell-too", 1, "The line about the cell counts as a warning here."), item("lock", "bezel", 60, "Keeps hands off the drives."),
          item("who-was-it", "door-list", 1, "The rota says who was in the shop."), item("false-alarms", "reseat", 1, "Two shops had a lid that didn't lie flush."),
          item("other-watch", "parts-list", 1, "To see what has changed after an opening.")],
         [("Shops with a flat cell", "41 of 60"), ("New cell", "every 4 years"), ("Extra time switched off", "none")]),
    case("locked-hall", "A row in a locked computer room", "A bank's hall with a guard, a list, cameras and locked racks.",
         ["Here nobody gets to a plug without a name on a list and a picture on a camera. If a lid is opened, three other records say so. The switch is a fourth one that costs nothing.",
          "Switching off 200 servers only to change a coin cell would cost more than the switch is worth here. This owner changes the cell when a server is open for another reason, and doesn't rely on the switch meanwhile."],
         [item("cell-plan", "on-warning", 1, "Done with the next repair."), item("messages", "send-openings", 1, "Compared with the list of repairs."), item("lock", "locked-rack", 1, "Does most of the work."),
          item("who-was-it", "camera", 1, "Says who, which the switch can't."), item("false-alarms", "check-cable", 1, "When an alarm has no name beside it."), item("other-watch", "seals", 1, "For new servers on their way in.")],
         [("Records of an opening", "4"), ("Worth switching off for", "no")]),
]
