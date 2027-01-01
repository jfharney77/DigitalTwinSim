"""Three customers: one it is made for, one near the limit, and one who should leave it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hiring-firm", "A firm that hires every week", "A sales company takes on ten people a week, all over the country, and most of them never see the office.",
         ["Each laptop goes from the factory straight to a home. It is a week old when the box is opened. The new employee signs in, half a gigabyte arrives, and the first call can start before the coffee is cold.",
          "Without the service each of the ten would pull 7 GB over a line at home. That is only 19 minutes on a good one, and an hour and a half at 10 Mb/s, before anything is installed. And when it goes wrong, "
          "the person who has to put it right has been with the firm for ten minutes.",
          "The firm keeps no stock. The six months never matter."],
         [item("loading", "in-factory", 10, "Ten a week."), item("manager", "intune", 1, "Already in use."), item("common", "full-set", 1, "All sales people get the same."), item("personal", "light-personal", 1, "Mail and settings."),
          item("waiting", "straight-home", 10, "From the factory to the door."), item("check", "portal", 1, "Enough, without a stock.")],
         [("Over the home line", "0.5 GB"), ("Age when opened", "about a week"), ("Verdict", "made for this")]),
    case("school", "A school that orders in spring", "A school orders 300 laptops in April, when the money is there, and hands them out in September.",
         ["Closed in late April and opened in early September: four and a half months. That is inside the six, with a few weeks to spare.",
          "The danger is the rest. Twenty laptops stay in a cupboard for pupils who come later in the year, and from November on they are too old. The school orders those twenty without the service, or signs in to "
          "them once in September.",
          "Three hundred laptops with 7 GB each would have been 2.1 terabytes over the school's own line in the first week. That is what the service saves here."],
         [item("loading", "in-factory", 280, "Handed out in September."), item("loading", "at-home", 20, "The spares."), item("manager", "intune", 1, "The six months count."), item("common", "full-set", 1, "Same for all."),
          item("personal", "light-personal", 1, "Class and name."), item("waiting", "small-stock", 20, "Loaded when needed."), item("check", "date-label", 300, "April, written on each box.")],
         [("Age when opened", "4.5 months"), ("Limit", "6 months"), ("Kept off the school's line", "2.1 TB")]),
    case("spare-cupboard", "Fifty laptops, just in case", "A furniture maker buys fifty laptops every other year and takes one out of the cupboard whenever an old one breaks.",
         ["About two laptops a month leave the cupboard. After six months twelve are in use, and thirty-eight are too old for what was paid for them. In this story each of those would begin again, with 7 GB over the "
          "line and a call to the IT office first.",
          "This buyer should not take the service. The laptops are handed out in a building with a fast line, where 7 GB are a matter of minutes. Ordering fewer at a time would help more than any loading in the factory."],
         [item("loading", "at-home", 50, "Loaded in the building, on the day."), item("manager", "intune", 1, "Works without the service."), item("common", "small-set", 1, "The first few programs, then the rest."),
          item("personal", "light-personal", 1, "Little."), item("waiting", "big-stock", 50, "Up to two years."), item("check", "no-check", 1, "Not needed, since nothing expires.")],
         [("Used within six months", "12 of 50"), ("Too old after that", "38 of 50"), ("Verdict", "leave it")]),
]
