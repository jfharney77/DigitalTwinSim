"""What the PowerStore 500T twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Both arrays have this many slots at the front.
SLOTS = 25
#: Slots 21 to 24 of the models 1000 to 9200.
RESERVED = {"500T": 0, "1200T": 4}
#: Write-cache drives that a 1200T really has, in slots 23 and 24.
CACHE_DRIVES_1200T = 2
SHELVES = 3
SHELF_SLOTS = 24
DRIVE_SIZES_TB = (1.92, 3.84, 7.68, 15.36)
BIGGEST_TB = DRIVE_SIZES_TB[-1]
FIRST_ORDER = 12

_READ = "2026-12-30"
_PAPER = ("Dell PowerStore: Introduction to the Platform, H18149, May 2024",
          "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf")
_BOTH = ("Dell PowerStore: Introduction to Gen 1 and Gen 2 Platforms",
         "https://www.dell.com/en-us/infohub/articles/dell-powerstore-introduction-to-gen-1-gen-2-platforms")
_PAGE = ("Dell, PowerStore 500T product page", "https://www.dell.com/en-us/shop/ipovw/powerstore-500t")
_AVAILABLE = ("Dell PowerStore: Persistent Data Availability",
              "https://www.dell.com/en-us/infohub/articles/dell-powerstore-persistent-data-availability-2")
_GROUP = ("Dell PowerStore: Clustering and High Availability", "https://www.dell.com/en-us/infohub/articles/dell-powerstore-clustering-and-high-availability")

FACTS = [
    from_dell("On the models 1000 to 9200, \"Slots 21 through 24 are reserved for NVMe NVRAM drives\". On the 500, slots 0 through 24 take data drives.", *_PAPER, _READ),
    from_dell("The 1200T has two of these write-cache drives, in slots 23 and 24. The larger models have four. All of them keep four slots for the purpose.", *_PAPER, _READ),
    from_dell("The 500 keeps new writes in memory, and they are \"mirrored to the peer node before the host is acknowledged\".", *_PAPER, _READ),
    from_dell("When the power fails, a battery in each node keeps it running long enough to save the newest writes to a 240 GB module inside. The node "
              "then switches off.", *_BOTH, _READ),
    from_dell("The 500 is a \"dual-node, single-socket\" machine, with one processor in each of its two nodes.", *_BOTH, _READ),
    from_dell("The larger models have two processors in each node.", *_PAPER, "2026-12-29"),
    from_dell("The same battery steps in when both nodes report that they are too hot.", *_AVAILABLE, _READ),
    from_dell("Models that can be given bigger nodes with the drives in place: 1200T to 3200T, 3200T to 5200T, 5200T to 9200T, and the older ones to their successors. The 500 is "
              "not in the list. The paper doesn't say that it is impossible.", *_PAPER, _READ),
    from_dell("The 500T takes up to 97 drives with three extra shelves of 24, in sizes from 1.92 to 15.36 TB, and up to 388 drives in a group of arrays. The page is up and "
              "names no end of sale.", *_PAGE, _READ),
    worked_out("25 slots less 4 are 21, so 16% of the front is reserved. With drives of 15.36 TB, 25 slots are 384 TB and 21 are 322.56 TB, before anything is taken off for "
               "protection. With three shelves of 24 it is 97 drives against 93."),
    from_dell("Up to four arrays can work as one group, and data can be moved from one to another while servers use it. A 500T can join only if it has an extra card with Ethernet sockets.", *_GROUP, "2026-12-31"),
    illustrative("The first order of 12 drives, the years in the story, and the two customers. How long the battery lasts and how much lies in memory was not found."),
]

#: What was built differently from product_specs/DellPowerStore500T.md, and why.
CHANGES = [
    "A step was added in which the power fails, because the battery is what pays for the four extra slots. The spec has it only in its facts.",
    "Dell's papers that could be read don't say how new writes are kept while one node is away for repair, so the twin leaves that open.",
    "The spec's list of upgrades is from a paper of May 2024. A newer edition lists one more, 3200Q to 5200Q, and still none for the 500.",
    "The spec names a second array in the same group as the way to grow. Dell's paper allows it, and only for a 500T that has an extra Ethernet card, so the options say so.",
]
