"""Two buyers: a traveller with one bag, and an office that wants one charger for everybody. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("one-bag", "One charger in the bag", "An engineer travels with a Pro Max 18 Plus, a tablet and a telephone, and would like to carry one charger.",
         ["Dell's adapter does it. The telephone and the tablet ask for their few watts and get them. The laptop asks for 280 when a simulation runs, and gets those too.",
          "One thing at a time, though. As far as we could find, there is one cable, so the telephone waits until the laptop is done, or it hangs on the laptop.",
          "On a trip with only mail and slides the engineer can leave the adapter at home and take a small one. The battery fills overnight. What doesn't work is a day of simulations on a borrowed charger."],
         [item("charger", "dell-280", 1, "The only one that carries full load."), item("device", "pro-max", 1, "Wants up to 280 W."), item("device", "small-things", 2, "Take what they need."),
          item("rules", "private-step", 1, "Between Dell and Dell."), item("cable", "own-cable", 1, "Made for all of it."), item("load", "full-load", 1, "Simulations on the road.")],
         [("Chargers in the bag", "1"), ("Watts for the laptop", "all 280")]),
    case("one-model", "One charger model for the whole office", "An office stocks a single 240 W charger from another maker for its 60 laptops, and wonders why two of them get slow.",
         ["Fifty-eight laptops ask for 65 to 140 W, and the charger is more than enough. For them the plan is a good one, and cheaper chargers would do as well.",
          "The other two are Pro Max laptops that render film. At full load each is short of at least 40 W, and of 184 W if it treats the charger as the generation before it did. The battery goes down while the "
          "charger is plugged in, or the laptop slows down. The plug fits, so nobody suspects the charger, and a warning on the screen is quickly clicked away.",
          "The office should buy two of Dell's adapters, about 370 dollars, and put a coloured ring on the cables. For the 58 others, 280 W would be money for nothing."],
         [item("charger", "other-240", 58, "More than enough for ordinary laptops."), item("charger", "dell-280", 2, "One for each Pro Max."), item("device", "others-laptop", 58, "65 to 140 W each."),
          item("device", "pro-max", 2, "The two that render."), item("rules", "twenty-eight", 58, "The highest step most of them know."), item("cable", "own-cable", 2, "Marked with a ring."),
          item("load", "full-load", 2, "Only these two.")],
         [("Laptops short of power", "2 of 60"), ("Cost of the cure", "about 370 dollars")]),
]
