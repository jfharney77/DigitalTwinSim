"""What the All-Flash Ready Node twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's published counts for the Ready Node.
NODE_TB = 220
DATA_DRIVES = 20
CACHE_DRIVES = 4
DATA_DRIVE_TB = 15.36
RAID_GROUPS = 2
PARITY_PER_GROUP = 2
#: The most one DD6410 holds, and one DD9410.
DD6410_TB = 256
DD9410_TB = 768
#: One square of a store on the map.
SQUARE_TB = 2

#: The story. None of these is a measurement.
HELD_TB = 200
NEW_TB = 50
NEW_FOR_FIRST_BOX_TB = 10
SHARED_CARELESS_TB = 40
SHARED_SORTED_TB = 10

#: The drives, added up.
RAW_TB = DATA_DRIVES * DATA_DRIVE_TB
PARITY_TB = RAID_GROUPS * PARITY_PER_GROUP * DATA_DRIVE_TB
UNEXPLAINED_TB = RAW_TB - PARITY_TB - NODE_TB

_ARTICLE = ("Dell InfoHub, Dell PowerProtect Data Domain All-Flash Ready Node",
            "https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-all-flash-ready-node")
_SHOP = ("Dell product page, Data Domain All-Flash Ready Node", "https://www.dell.com/en-us/shop/ipovw/power-protect-dd-af-ready-node")
_SHEET = ("Dell PowerProtect Data Domain appliances spec sheet, H12927",
          "https://www.delltechnologies.com/asset/en-sg/products/data-protection/technical-support/h12927-dellemc-powerprotect-dd-ss.pdf")
_FAMILY = ("Dell PowerProtect Data Domain family data sheet",
           "https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf")
_ADMIN = ("Data Domain Operating System 6.1 Administration Guide",
          "https://www.delltechnologies.com/asset/en-us/products/data-protection/technical-support/docu85190.pdf")

FACTS = [
    from_dell("The Ready Node \"comes fully populated with all the disks with a maximum capacity of 220TBu\". It has no cloud tier.", *_ARTICLE, "2026-12-30"),
    from_dell("All three expansion shelves on Dell's spec sheet are marked \"N/A\" for the Ready Node.", *_SHEET, "2026-12-30"),
    from_dell("Twenty 15.36 TB flash drives hold the data, ten on each of two PERC H965i cards in RAID 6. Four of 3.84 TB are the cache. A BOSS-N1 card holds the "
              "hypervisor.", *_ARTICLE, "2026-12-30"),
    from_dell("The customer installs and maintains VMware ESXi 8.0 or later and vCenter. The node takes a capacity licence of its own, and a Data Domain Virtual Edition "
              "cannot be turned into one.", *_ARTICLE, "2026-12-30"),
    from_dell("400 mixed streams at once, and two network cards with two 25 Gb/s ports each.", *_ARTICLE, "2026-12-30"),
    from_dell("The server under it is a PowerEdge R760.", *_ARTICLE, "2026-12-27"),
    from_dell("2U, 1,260 W with 24 SSDs and the boot card, and up to 11 PB of backups before blocks are shared.", *_SHOP, "2026-12-30"),
    from_dell("A site with more than one Data Domain \"must consistently backup the same client system or set of data to the same Data Domain system\". This is in a guide "
              "for an older release, 6.1.", *_ADMIN, "2026-12-30"),
    from_dell("Other sizes: DD6410 from 12 to 256 TB, DD9410 from 192 to 768 TB, all-flash DD9910F from 272 to 544 TB.", *_FAMILY, "2026-12-30"),
    from_dell("Dell weighs the DD6410 with 4 SSDs and 20 hard drives in it, and grows it with ES120 shelves of 8 TB hard drives.", *_SHEET, "2026-12-30"),
    worked_out("20 drives of 15.36 TB are 307.2 TB. RAID 6 gives up two drives in each group of ten, 61.44 TB. That leaves 245.76 TB, and 220 of it is sold as usable. "
               "Dell does not say where the other 25.76 TB goes."),
    worked_out("20 data drives and 4 cache drives fill the 24 bays at the front of an R760."),
    illustrative("The twin assumes that no Data Domain lends blocks to another one, and Smart Scale, which can move whole backups between systems, does not change that. No page read says so "
                "in one sentence."),
    illustrative("The 200 TB already held, the 50 TB that arrive, how the new blocks split, and the 40 and 10 TB that both boxes meet. Dell gives no such figures. "
                 "Yours depend on your own machines."),
]

#: What was built differently from product_specs/DellPowerProtectDDReadyNode.md, and why.
CHANGES = [
    "The spec only inferred that a Ready Node cannot be expanded. Dell's article says it comes fully populated, and its spec sheet marks every shelf N/A, so the twin "
    "says it plainly.",
    "The spec's 400 write and 110 read streams are given here as 400 mixed streams, which is how the article reads today.",
    "The provider in the use cases is sent to a DD9410 and not a DD6410, because 50 TB a year from 200 TB fills the DD6410 after one year.",
    "The map leaves out fans, supplies and processors, so there is no comparison with the R760's own pictures.",
]
