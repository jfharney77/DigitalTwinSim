"""Two owners, one for whom the single ticket is worth its price and one for whom it isn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("four-hundred-laptops", "400 laptops, kept for four years", "A county office wants no surprises after the budget is fixed.",
         ["Its people work away from a socket most of the day, so many batteries will be worn before the fourth year. With the service each laptop has one new battery to come, and the cost is known on the day of purchase.",
          "The county should expect the months to look odd in a report. A laptop whose battery is replaced in month 18 has no cover from month 21 on. A second worn battery in the fourth year is the county's own to buy, so a few "
          "loose ones belong in the budget as well."],
         [item("term", "three-years", 400, "The laptops stay for four years."), item("first-battery", "ordinary-battery", 400, "One year of warranty each."),
          item("purchase", "with-the-laptop", 400, "Some of Dell's text says that the longest kind must be."), item("proof", "firmware-sign", 400, "The data the laptops send shows it."), item("old-battery", "send-back", 400, "Dell takes them.")],
         [("New batteries at most", "1 for each laptop"), ("Cover ends", "with that battery, or in month 48")]),
    case("desk-laptop", "One laptop that lives on a desk", "An accountant works at a desk with the charger in, and takes the laptop out twice a month.",
         ["The battery is hardly used and may never be called poor. Then the ticket is never torn off, and the money bought certainty and nothing else.",
          "A dealer lists three years of the service at $179.00 and a 51 Wh battery at $112.49. This owner should skip the service, and spend the money on a battery only if one is needed. If the laptop is hard to open, the price of "
          "having it fitted belongs in that sum."],
         [item("term", "no-service", 1, "A battery bought when it is needed costs less."), item("first-battery", "ordinary-battery", 1, "Hardly ever used without the charger."), item("old-battery", "dispose", 1, "If it ever comes to that.")],
         [("Paid in advance", "nothing"), ("If the battery is worn once", "about $112 for one like the dealer's")]),
]
