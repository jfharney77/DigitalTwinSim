"""One firm whose machines stay put, and one lab whose machines never do. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("stay-at-home", "Two hundred machines that rarely move", "A manufacturer runs its order book, its mail and its planning on four servers.",
         ["The machines were placed once, and they move when a server gets new firmware, about four times a year. For the rest of the time every read is answered inside the server. "
          "The network carries second copies and little else, so ordinary 25-gigabit ports are enough.",
          "After each round of updates the first day is a little slower. With 1,000 GB in a machine and 200 used in a day, 133 come across. The planners notice nothing "
          "if the updates are done on a Friday evening."],
         [item("licence", "xc-core", 4, "They have a contract with Nutanix already."), item("copies", "two-copies", 1, "One server may fail."),
          item("cluster", "four-nodes", 4, "Three carry the load and one is spare."), item("moving", "by-hand", 1, "Only for updates."),
          item("network", "net-25", 4, "Little crosses it."), item("store", "inside", 1, "This is what makes it quick.")],
         [("Moves in a year", "about 4 for each machine"), ("At home most of the time", "all that is used")]),
    case("always-moving", "A lab that shifts everything every hour", "A test lab gathers its machines on as few servers as possible and switches the others off to save power.",
         ["Every hour the lab packs its machines together, and most of them land on another server. Each time, two thirds of what they reach for has to come over the network, and "
          "before it has settled they are moved again. The lab lives in the second step of this twin for ever.",
          "It pays for drives in every server and gets the speed of a shared box, with a busier network. It can't simply switch off a server either, because second copies are on it.",
          "This lab should let the machines stay for days at a time, or buy servers with few drives and a storage array beside them. With the data outside, a move costs nothing."],
         [item("licence", "xc-core", 8, "If it keeps this kind of cluster."), item("copies", "two-copies", 1, "Test data."), item("cluster", "many-nodes", 16, "One part in fifteen is there by chance."),
          item("moving", "automatic", 1, "The habit that costs it the benefit."), item("network", "net-100", 16, "Almost every read crosses it."),
          item("store", "outside", 1, "The better answer for machines that never settle.")],
         [("At home after a move, 16 servers", "66 of 1,000 GB"), ("Time to settle", "never given")]),
]
