"""Two owners, one who has to prove what happened to a lost laptop and one who sells old ones. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "A hospital that has to prove it", "400 laptops with patients' records. When one is lost, the hospital has to show that nobody could read it.",
         ["About four of the 400 go missing in a year. For each of them somebody asks the same question: was it locked, and when? With the program on the laptop Absolute logs the order and the moment the laptop reported that it was locked. "
          "Without it there is only a guess.",
          "The hospital keeps twenty spare laptops in a cupboard, still in their boxes. Those are the ones the twin warns about. If one of them goes missing, the answer is that nobody will ever know. So the "
          "hospital starts each spare once and lets it go online before it goes into the cupboard. At ten minutes each, that is about three hours of work.",
          "The disks are encrypted as well. An order to lock never reaches a laptop that stays offline, and then encryption is all there is."],
         [item("waking", "by-hand", 400, "The twenty spares too, before they go into the cupboard."), item("setting", "enabled", 400, "As delivered."),
          item("plan", "control", 400, "Locking and deleting are what the hospital has to prove."), item("reaction", "delete", 1, "The entry in the console is the proof."), item("leaving", "release", 1, "Written into the disposal form.")],
         [("Laptops that can come back", "400 of 400"), ("Extra work for the spares", "about 3 hours"), ("Still needed", "encrypted disks")]),
    case("school", "A school that sells its old laptops", "A school replaces 60 laptops a year and sells the old ones to families.",
         ["The school bought the protection for the years in which children carry the laptops around. After four years the laptops are sold for $80 each, and most of the families wipe them on the first evening.",
          "If the school forgot to release them, the program comes back. A family then owns a laptop that reports to a school, and that the school could lock by mistake. The family can't change it. They have to call "
          "the school, and the school has to find somebody who still has the password for the console.",
          "For this buyer the most important part of the product is the list for the last day: release first, wipe second, sell third. A school that can't be sure of keeping to that should not buy the protection, and "
          "should rely on encrypted disks alone."],
         [item("waking", "first-user", 60, "The laptops go straight into the classroom, not on a shelf."), item("setting", "enabled", 60, "As delivered."), item("plan", "visibility", 60, "Enough to find a laptop left on a bus."),
          item("reaction", "locate", 1, "Most missing laptops are at a pupil's home."), item("leaving", "release", 60, "Before the sale, every one.")],
         [("Laptops to release each year", "60"), ("If forgotten", "families who are watched by a school"), ("Alternative", "encrypted disks and nothing else")]),
]
