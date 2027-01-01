"""Two buyers whose databases differ in one thing: where the data lives. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("wholesaler", "A wholesaler whose order book fits in memory", "The database holds two years of orders, about 200 GB, and needs 900,000 orders a minute on the busiest day.",
         ["All of it fits in 384 GB of memory, so the first test is the one that counts. There 24 cores do 1,017,429 orders a minute, and that is enough with an eighth to spare.",
          "The 32-core would do a ninth more, which nobody here is waiting for. The money is better put into memory, because once the order book has outgrown it the 24-core drops to 740,574. That is too "
          "little for this shop."],
         [item("processor", "epyc-9255", 1, "Passes 900,000 while the data is in memory."), item("memory", "full-memory", 1, "Room for the order book to grow."),
          item("bays", "nvme-8", 8, "As tested."), item("cards", "no-riser", 1, "One database, one network card."), item("boot-drive", "boss", 1, "Leaves the bays free."),
          item("supplies", "w800", 2, "One may fail.")],
         [("Orders a minute, as tested", "1,017,429"), ("Of what 32 cores do", "90%"), ("Money left goes to", "memory")]),
    case("ten-years", "A firm with ten years of orders on the drives", "The database is several terabytes, and its reports go through all of it.",
         ["Most of what it reads is not in memory and never will be. So the second test counts, and there the last eight cores bring 169,747 of the 910,321 orders, almost a fifth.",
          "This firm should buy the 32-core. It should also know that it is at the end of the road: no larger processor fits this server. If it needs a million orders a minute from its drives, the "
          "R4715 is the wrong server, whatever processor is in it."],
         [item("processor", "epyc-9335", 1, "The last eight cores earn their place here."), item("memory", "full-memory", 1, "Every read that stays off the drives helps."),
          item("bays", "nvme-8", 8, "The drives carry this database."), item("cards", "with-risers", 1, "A quicker network for the reports."), item("boot-drive", "boss", 1, "Leaves the bays free."),
          item("supplies", "w1100", 2, "A full server.")],
         [("Orders a minute, as tested", "910,321"), ("With 24 cores", "740,574"), ("Room to grow", "none in this server")]),
]
