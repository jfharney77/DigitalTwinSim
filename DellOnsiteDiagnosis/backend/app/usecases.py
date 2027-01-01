"""Forty shops that need it and a data center that doesn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("forty-shops", "Forty shops with one server each", "A chain of shoe shops has a small server under the stairs of every shop and two computer people at head office.",
         ["When a server fails, the shop's staff should find the fault by telephone. They are willing, and they don't know what they are looking at. In the twin's figures that is four hours for each fault, wrong parts and two faults in ten that are never put right.",
          "With Onsite Diagnosis they open the door and go on selling shoes. The server is down until the second visit, so each shop needs a way to sell for two or three days without it. That emergency plan is worth more than the quicker choice for the first visit."],
         [item("finding", "onsite", 40, "For every shop."), item("people", "knows-shoes", 1, "Shop staff."), item("speed", "next-day", 40, "The shops can bridge a few days."), item("contract", "with-onsite", 40, "The second visit hangs on it."),
          item("limits", "fair-use", 1, "Head office decides who may call.")],
         [("Own hours for ten faults", "2.5 and not 40"), ("Not put right", "none, against 2 of 10"), ("Two visits", "7 of 10")]),
    case("own-technicians", "A data center with its own technicians", "A bank has 600 servers in one building and people in three shifts who know every one of them.",
         ["Here somebody who knows the machine is beside it within five minutes. Two hours later the part is known, and the technician comes once. With Onsite Diagnosis six more faults in ten would take a second visit, and each would last longer.",
          "This buyer should leave it. The money is better spent on spare parts in the building, or on the right to order parts online without a telephone call. One small office of the bank, far away and without technicians, is another matter. The service "
          "can be bought for that one alone."],
         [item("finding", "telephone", 600, "Quicker with people like these."), item("people", "knows-servers", 1, "Three shifts."), item("speed", "same-day", 1, "Only for the small office."), item("contract", "with-onsite", 600, "They have that anyway."),
          item("limits", "fair-use", 1, "No question here.")],
         [("Two visits by telephone", "1 of 10"), ("Two visits with the service", "7 of 10"), ("Own hours saved", "17.5 for ten faults")]),
]
