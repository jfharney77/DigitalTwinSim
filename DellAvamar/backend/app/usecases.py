"""Two buyers on either side of the question. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("forty-shops", "Forty shops with nearly the same server", "A chain has a server with 1,000 GB in each shop and a line of 40 GB an hour to each.",
         ["Forty servers hold 40,000 GB. On an ordinary night each sends 2 GB, so 80 GB arrive at headquarters, and no shop's line is busy for more than a few minutes. The shops all "
          "run the same programs, and what the first has sent the other thirty-nine never send.",
          "The bad day is a different sum. If a shop's server is lost, a restore over its line takes 25 hours, and the shop can't sell for that long. So the chain keeps one spare server at "
          "headquarters. It is filled there in two or three hours and driven to the shop.",
          "The chain already runs Avamar. If it were starting now, it would first ask Dell about PowerProtect Data Manager."],
         [item("where", "ship-it", 1, "A van is faster than the line."), item("first-copy", "by-disk", 40, "Forty first copies would block the lines."),
          item("form", "virtual-edition", 1, "The store runs on servers it owns."), item("clients", "file-server", 40, "One in each shop."),
          item("line-speed", "thin", 40, "Enough for every night."), item("successor", "keep-avamar", 1, "It is in use already.")],
         [("Sent on an ordinary night", "80 GB for all forty"), ("One shop back over its line", "25 hours"), ("One shop back by van", "a few hours")]),
    case("film-studio", "A film studio", "Its server gets 300 GB of new pictures every day.",
         ["New pictures are new. Yesterday's list doesn't know them, and neither does any other branch. If all 300 GB are new, they need the line of 40 GB an hour for 7.5 hours, "
          "every night, and one late evening is enough to miss the morning.",
          "The studio should not buy this for its thin line. It needs a store in its own building, where new files and a restore both travel fast, and a second copy that leaves "
          "the house on something other than this line."],
         [item("where", "branch-store", 1, "New data stays in the house."), item("clients", "file-server", 1, "Files that are new each day."), item("line-speed", "thick", 1, "Inside the building."),
          item("successor", "data-manager", 1, "A new buyer begins there.")],
         [("Sent each night over the thin line", "300 GB, 7.5 hours"), ("Saved by asking first", "next to nothing")]),
]
