"""One buyer the 500T fits, and one who should buy the next model up. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("branch-office", "A branch office with 12 drives", "A clinic keeps the data of forty virtual servers in one room and buys an array to last six years.",
         ["Twelve drives of 7.68 TB are 92.16 TB before protection. The front has 13 free slots, so the store can more than double without a second box in the rack. On a 1200T it would be nine.",
          "The clinic needs room and not speed. In six years its data will have doubled, but the number of people who work with them won't have. The 500T's missing path to a larger "
          "model costs this buyer nothing.",
          "There should still be a battery supply for the whole room. The batteries in the nodes save the newest writes and then let the array go dark."],
         [item("model", "model-500t", 1, "Room matters, speed doesn't."), item("front", "twelve", 1, "Room for 13 more."), item("shelves", "no-shelf", 1, "Not for years."),
          item("newest", "in-memory", 1, "Comes with the model."), item("network", "ethernet", 2, "One set of cables for each node."), item("growth", "second-array", 1, "If it ever comes to that.")],
         [("Free slots after the first order", "13"), ("On a 1200T", "9"), ("Before protection", "92.16 TB")]),
    case("growing-shop", "A shop that doubles every year", "An online shop has 20 drives' worth of data today and twice as many customers each year.",
         ["Twenty drives fit into either array. The 500T has five slots left and the 1200T one, and that looks like a point for the 500T.",
          "But this buyer won't run out of slots first. In two years the processors will be the limit. The 1200T can then get larger nodes in place of its own, with every drive where it is. "
          "The 500T would need an extra Ethernet card, a second array beside it and a move of all the data.",
          "So this shop should buy the 1200T, and treat the four slots as the price of being able to change its mind."],
         [item("model", "model-1200t", 1, "It can be given bigger nodes."), item("shelves", "no-shelf", 1, "20 drives fit at the front."), item("newest", "on-drives", 1, "Comes with the model."),
          item("network", "ethernet", 2, "Both nodes."), item("growth", "new-nodes", 1, "Planned for the third year.")],
         [("Data slots given up", "4 of 25"), ("What they buy", "a listed way to a 3200T"), ("Free slots after the first order", "1")]),
]
