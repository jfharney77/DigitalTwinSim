"""Two buyers: one who needs both characters, one who will never meet the second. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("site-engineer", "By hand in the hall, by numbers at the desk", "An engineer inspects machines in a hall and works out the results at a desk.",
         ["In the hall the tablet is in one hand for two hours. The engineer takes pictures, ticks boxes and signs. The processor has almost nothing to do, so the quieter and cooler mode costs nothing.",
          "At noon a calculation has to run that is worth 300 of our photos. If it is started on the way back, in the hands, it needs up to three hours. Put on its leg first, it needs two. The rule for this person is short: start the long job when the tablet stands."],
         [item("place", "handheld", 1, "In the hall."), item("place", "on-its-leg", 1, "For the calculation."), item("processor", "ultra-7", 1, "It comes with the better heat spreader."), item("setting", "ultra-performance", 1, "Only at the desk."),
          item("keyboard-cover", "with-keyboard", 1, "For the report."), item("battery-kind", "long-life", 1, "Charged every day."), item("work", "long-jobs", 1, "One a day.")],
         [("Calculation in the hands", "up to 3 hours"), ("Calculation on the leg", "2 hours")]),
    case("reader", "Somebody who reads and signs", "A manager reads contracts, answers mail and joins video calls.",
         ["Nothing here keeps a processor busy for long. The tablet will feel the same on the table and on the sofa, and the 51% in the brochure isn't a reason to buy it.",
          "At $2,833 this is an expensive way to read. If the person never needs the speed of a laptop, a simpler tablet does the same. If they want a laptop most of the time, an ordinary one with its processor under the keyboard has no such question. And before ordering, they should ask Dell how long this model "
          "will still be sold, because it has already gone from the shops in Britain, Australia and New Zealand."],
         [item("place", "handheld", 1, "Most of the day."), item("processor", "ultra-5", 1, "More than enough."), item("setting", "optimized", 1, "Never touched."), item("keyboard-cover", "without-keyboard", 1, "Mail is short."),
          item("battery-kind", "standard-battery", 1, "Enough for the day."), item("work", "reading-writing", 1, "Nothing long.")],
         [("Difference they notice", "none"), ("Better bought as", "a simpler tablet or an ordinary laptop")]),
]
