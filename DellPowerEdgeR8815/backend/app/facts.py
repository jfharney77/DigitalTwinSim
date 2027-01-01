"""What the PowerEdge R8815 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

DRIVES = 20
DRIVE_TB = 245.76
#: What twenty of the largest drives hold, in whole terabytes.
BOX_TB = int(DRIVES * DRIVE_TB)

#: One drive of this size, Kioxia's figures. GB/s.
READ_GBPS = 12.0
WRITE_GBPS = 3.5
DRIVE_W = 30

#: The cluster of the story: free network for the copying, and a working day.
COPY_NETWORK_GBIT = 400
WORKDAY_H = 8
SMALL_BOXES = 20

_PAGE = ("Dell PowerEdge R8815, product page", "https://www.dell.com/en-us/shop/ipovw/poweredge-r8815")
_LC9 = ("Kioxia LC9 E3.L drives, product page", "https://www.kioxia.com/en-jp/business/ssd/enterprise-ssd/lc9-e3l.html")

FACTS = [
    from_dell("Up to 20 bays for long E3.L drives of 245.76 TB, 4.91 PB in all. Or up to 20 short E3.S drives of 61.44 TB, 1.23 PB in all. Sold through Contact Sales, with no price shown.", *_PAGE, "2026-12-30"),
    from_dell("1U high and 95.9 cm deep. One 6th generation AMD EPYC processor with up to 256 cores, 16 memory slots, up to 3 PCIe slots of the 6th generation. At most 23.28 kg.", *_PAGE, "2026-12-30"),
    from_dell("The slot for the usual network card, OCP 3.0, is of the 4th generation and four lanes wide.", *_PAGE, "2026-12-30"),
    from_dell("Two power supplies that cover for each other, 800 to 1,800 W.", *_PAGE, "2026-12-30"),
    from_other("A Kioxia E3.L drive of 245.76 TB reads 12,000 MB/s and writes 3,500 MB/s in long pieces, may be filled about 0.3 times a day in pieces of 16 KiB and 0.075 times in pieces of 4 KiB, and takes 30 W at work.", *_LC9, "2026-12-30"),
    from_other("Four lanes of PCIe 4 carry about 7.9 GB/s each way. 400 Gb/s are 50, so such a network card has to go into one of the three wide slots.",
               "TrueNAS, interconnect maximum effective data rates", "https://www.truenas.com/docs/references/performance/interconnect-data-rates/", "2026-12-31"),
    from_other("An E3.L drive is 142.2 mm long and an E3.S drive 112.75 mm.", "Kioxia, EDSFF E3 form factor", "https://americas.kioxia.com/en-ca/business/ssd/solution/edsff/e3.html", "2026-12-31"),
    worked_out("With drives of 4 TB the same room would take 4,915 / 4, which is more than 1,200 drives."),
    worked_out("20 x 245.76 = 4,915 TB. 400 Gb/s are 50 GB/s or 180 TB an hour. 4,915 / 180 = 27.3 hours, and 246 / 180 = 1.4 hours."),
    worked_out("Twenty drives together read 240 GB/s and write 70 GB/s. The network at 50 is the slowest of the three, and from 560 Gb/s on the writing is. To fill one drive takes 245.76 TB / 3.5 GB/s = 19.5 hours."),
    illustrative("Every piece of data is kept twice, in two different boxes. The other boxes have room for the copies on twenty drives, and 400 Gb/s of network can be given to the copying."),
    illustrative("Which maker's drives Dell puts in is not on the page. Kioxia's figures stand in for them."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerEdgeR8815.md, and why.
CHANGES = [
    "The copying runs between the other boxes, from the pieces that are left to free room, because the dead box can't send anything. The spec drew the cable at the back of the server itself.",
    "The spec gives no place in the box for the parts behind the drives, and Dell's page has no drawing. They are sorted from front to back by kind and not placed.",
    "Left open: whether a full set of the largest drives can be ordered today, and at which room temperature. Dell's page lists sizes and names no limits.",
]
