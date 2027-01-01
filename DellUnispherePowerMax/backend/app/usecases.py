"""One firm for which somebody waiting is the business, and one for which it is a loss. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("three-prices", "Three prices from one array", "A provider rents out storage to two hundred firms and wants to offer it at three prices.",
         ["The provider sells Diamond, Silver and Bronze from the same machine. On most days the machine is half empty, and without a floor every Bronze customer would get "
          "Diamond's speed for Bronze's money. Then the array fills up, and all of them ring on the same morning.",
          "With the floor, Bronze is answered after about 7.2 ms on the first day and on the busiest. When a Diamond customer doubles their load, Bronze is slowed for a "
          "while, by about 36 ms at the longest. The contract should say so.",
          "The work of the high ranks must fit into the array even on the worst day. If it doesn't, every rank below is at its longest pause and Diamond is late all the same."],
         [item("ranks", "diamond", 20, "Those who pay for it."), item("ranks", "silver", 60, "The middle price."), item("ranks", "bronze", 120, "The low price, and the ones who wait."),
          item("groups", "by-customer", 200, "One group for each contract."), item("floors", "sell-by-rank", 1, "Cheap feels cheap from the first day."),
          item("signs", "marginal-sign", 1, "The warning to order more array."), item("size", "room-for-diamond", 1, "The others can wait.")],
         [("Bronze on an idle array", "7.2 ms"), ("Bronze at its slowest", "about 36 ms"), ("Diamond", "0.6 ms, while it fits")]),
    case("half-empty", "An array that is never more than half busy", "An insurance firm has one large array, one budget and no busy hour to speak of.",
         ["Somebody has read about ranks and wants to tidy up: Diamond for the contracts, Bronze for the rest. At this firm the array uses 200 of its 400 at the busiest "
          "moment. Nobody is ever in anybody's way.",
          "Ranks would then do one thing only. Whatever is called Bronze is answered after 7.2 ms, where today it takes less than one. The array would wait on purpose, and "
          "nobody would gain by it.",
          "This firm should leave its groups without an aim, look at the load once a month, and come back to ranks when the unused part gets small."],
         [item("ranks", "optimized", 1, "The same for all, and nobody is held back."), item("groups", "by-application", 12, "Tidy, and ready for ranks later."),
          item("floors", "nobody-pays", 1, "A floor would only cost time."), item("size", "room-to-spare", 1, "Half of it is free.")],
         [("Unused at the busiest hour", "200 of 400"), ("What ranks would add", "waiting")]),
]
