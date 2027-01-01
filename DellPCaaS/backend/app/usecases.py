"""One company that should rent and one that should buy. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("doubling-firm", "Twice as many people every year", "A software firm grows from 100 to 200 people within a year and has nobody who looks after laptops.",
         ["Each new person needs a laptop on the first day, set up and ready. Buying means money up front, and a cupboard that fills with whatever leavers hand in.",
          "Renting turns that into about 50 dollars a month for each person, help included. A year in which fewer people come is covered by the share that may go back early.",
          "Its weak spot is the list. People who work at home take laptops with them, and each one that is not sent back costs 600 dollars a year. So the firm writes down every laptop on the "
          "day it is handed out."],
         [item("own-or-rent", "rent", 200, "No money tied up."), item("term", "three-years", 1, "Good machines for people who write software."), item("numbers", "share-agreed", 1, "Growth may stop."),
          item("help", "full-support", 200, "There is no help desk."), item("return", "with-list", 1, "Most people work at home."), item("wiping", "wipe-with-proof", 200, "Customers ask for it.")],
         [("Rent for 200", "about $10,000 a month"), ("Months the laptops work", "98 of 100"), ("Weak spot", "forgotten laptops")]),
    case("workbench", "Eight years on a workbench", "A repair shop has five computers on its benches. They run one program and are replaced when they break.",
         ["These computers work for eight years, longer than the six this page assumes. Nothing lies in a cupboard, so there is no waste for a second owner to use up.",
          "Eight years of rent at 50 dollars a month would be 4,800 dollars for each computer, far more than one costs to buy. No contract runs that long either. This shop should buy, keep a "
          "spare on the shelf, and hand the old ones in for recycling."],
         [item("own-or-rent", "buy", 6, "Five and a spare."), item("help", "basic-support", 5, "The owner changes a drive without help.")],
         [("Better choice", "buying"), ("Rent it saves", "$4,800 for each"), ("Unused months", "hardly any")]),
]
