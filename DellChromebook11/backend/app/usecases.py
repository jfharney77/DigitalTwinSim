"""A school district that counts in months, and a family for whom the year makes no difference. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("district", "A school district that buys 300 a year", "A district gives every new class its own Chromebooks and uses them until they fall apart.",
         ["The buyer used to compare processors. Now the first column in the table is the last month of updates, and the second is the price divided by the months that are left.",
          "In January 2027 the C1126M has 113 months for $490, and the CC11260 has 101 for $500. For 300 laptops the later date is 3,600 months of use, and it costs $3,000 less.",
          "The district also wrote a line into its contract: no laptop with less than eight years to go on the day it is delivered. That is what keeps old stock out, however new the boxes look."],
         [item("last-day", "june-2036", 300, "The later date, and cheaper."), item("when", "early", 300, "In the first year after the release."), item("memory", "eight", 300, "They have to last."),
          item("shape", "plain", 300, "The lightest one."), item("wear", "battery", 300, "One new battery each, after about five years."), item("after", "recycle", 300, "Used to the end.")],
         [("Months left on delivery", "113"), ("Price for each month, with 8 GB", "$5.22"), ("In the contract", "at least 96 months to go")]),
    case("family", "A family, for three years", "A child needs a laptop until the next school, which will hand out its own.",
         ["For three years either model does. Both have more than eight years to come, and the family will not use them. The extra year of the C1126M is worth nothing here.",
          "So this buyer should look at the price alone. If a shop sells the CC11260 for $350, that is the better buy, even though it ends sooner. At list price it is not, because it costs ten dollars more.",
          "The later date pays only if the laptop is handed on. Whoever buys it used in 2030 gets 77 months with one and 65 with the other, and ought to ask."],
         [item("last-day", "june-2035", 1, "If a shop has it cheaper."), item("when", "old-stock", 1, "Fine for three years, at the right price."), item("memory", "four", 1, "Enough for homework."),
          item("shape", "touch", 1, "The child is nine."), item("wear", "spares", 1, "None needed. One charger more, perhaps."), item("after", "hand-on", 1, "To a cousin, with years to go.")],
         [("Months used", "36 with either"), ("Worth of the extra year", "nothing, unless handed on"), ("Decides", "the price in the shop")]),
]
