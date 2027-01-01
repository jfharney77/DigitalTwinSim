"""One buyer whose walls decide it, and one who has no walls yet. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("listed-house", "An office in a listed house", "The walls are two hundred years old, and nobody may drill into them.",
         ["Ten years ago the house was wired with good copper, thirty cables of Cat 6A and some of lesser grades. The architects now move large drawings all day and want them faster.",
          "Fibre isn't a question of money here. It isn't allowed. With the copper switch 36 of 48 places get the full speed on the day it is plugged in. The other twelve are meeting rooms and printers, which don't need it.",
          "The price is about 100 watts, day and night, which is some 900 kilowatt hours in a year. The cupboard gets warmer by as much, so its small fan should be looked at before the switch goes in."],
         [item("model", "copper-model", 1, "The walls stay shut."), item("cable-grade", "grade-6a", 30, "Measured first, all good."), item("cable-grade", "grade-6", 12, "Six short enough for full speed."),
          item("renewal", "renew-none", 1, "Not allowed, and not needed."), item("far-end", "client-10g", 36, "New cards for the drawing stations."), item("way-up", "two-uplinks", 2, "One can fail."), item("feeding", "ac-supplies", 2, "Mains.")],
         [("Full speed at once", "36 of 48"), ("Holes drilled", "none"), ("Extra power", "103 W")]),
    case("new-hall", "A new hall for servers", "Nothing is in the walls, because there are no walls.",
         ["The racks arrive next month, and every cable has to be bought. The one thing the copper switch is good at, using what is already there, is worth nothing here.",
          "So this buyer should take the fibre model. It draws 103 W less in ordinary use, and with ten switches that is a kilowatt around the clock that has to be neither paid for nor cooled. The links are also quicker by about two "
          "microseconds, which storage notices.",
          "Within a rack the fibre-type ports take short, cheap copper cables with the plugs already on them, so it needn't even be fibre."],
         [item("model", "fibre-model", 10, "Cooler and quicker."), item("renewal", "renew-all", 1, "All the cables are new in any case."), item("way-up", "four-uplinks", 4, "Servers that keep their ports busy."), item("feeding", "ac-supplies", 20, "Two in each switch.")],
         [("Power saved by ten switches", "about 1 kW"), ("Old cables wasted", "none, there were none")]),
]
