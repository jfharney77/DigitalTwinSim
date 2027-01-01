"""What the R260 twin rests on, and how each thing is known. Lengths in millimetres."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's own figures: how far each server reaches behind the front rail.
R250_MM = 563.0
R260_MM = 461.14
#: The R260 with its fixed supply on a cable: nothing stands out behind the rear wall.
R260_CABLED_MM = 426.6
#: The front cover stands in front of the rail, on either server.
COVER_R250_MM = 35.64
COVER_R260_MM = 35.6
#: To the R250's rear wall, not counting what stands out behind it.
R250_WALL_MM = 534.59
#: The rails Dell sells for these servers.
RAIL_KIT_MM = 622

#: The cabinet of the story.
CABINET_MM = 600
CABLE_MM = 75

_R260 = ("Dell PowerEdge R260 Installation and Service Manual, Chassis dimensions",
         "https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/chassis-dimensions?guid=guid-23338e2f-2a42-44e7-b271-3f21ddad0324&lang=en-us")
_R250 = ("Dell PowerEdge R250 manual, Chassis dimensions",
         "https://www.dell.com/support/manuals/en-al/poweredge-r250/per250_ts_ism_pub/chassis-dimensions?guid=guid-cdc44a48-eaac-4ddf-9669-125ef503aa86&lang=en-us")
_SHOP = ("Dell PowerEdge R260 product page", "https://www.dell.com/en-in/shop/ipovw/poweredge-r260")
_DRIVES = ("Dell PowerEdge R260 Installation and Service Manual, Drives",
           "https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/drives?guid=guid-bc1c1243-1719-45b2-9084-59f2358df6e6&lang=en-us")
_INSIDE = ("Dell PowerEdge R260 Installation and Service Manual, Inside the system",
           "https://www.dell.com/support/manuals/en-us/poweredge-r260/r260_ism/inside-the-system?guid=guid-59b7fa82-f062-4da4-ae07-7cf34e8b2f4b&lang=en-us")
_RAILS = ("Dell Enterprise Systems Rail Sizing and Rack Compatibility Matrix",
          "https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf")
_R250_GUIDE = ("Dell EMC PowerEdge R250 Technical Guide, on a shop's site",
               "https://cdn.shopify.com/s/files/1/0248/8539/5502/files/dell-emc-poweredge-r250-technical-guide.pdf")
_GUIDE = ("Dell PowerEdge R260 Technical Guide, on a reseller's site", "https://szerverplaza.eu/pdf/R260-Technical%20Guide.pdf")
_TODAY = "2026-12-29"

FACTS = [
    from_dell("The R260 is 461.14 mm deep to its furthest point and 426.6 mm to its rear wall. A front cover adds 35.6 mm in front. Without it, 22 mm "
              "stand in front of the rail.", *_R260, _TODAY),
    from_dell("With the supply on a cable, and without the cover, the R260 is 426.6 mm deep. One supply and no second: 450 W on 100 to 240 V, or "
              "700 W on 200 to 240 V. Up to five standard fans and one stronger one. At most 46.08 TB in small drives or 32 TB in large disks, and 9.61 kg.", *_SHOP, _TODAY),
    from_dell("The R250, the server before it, is 563 mm to its furthest point and 534.59 mm to its rear wall. Its cover adds 35.64 mm.", *_R250, _TODAY),
    from_dell("The R260 takes two 3.5-inch disks on cables, or up to six 2.5-inch drives. Four of the six can always be changed while it runs; with NVMe drives, "
              "the last two are listed as directly attached.", *_DRIVES, _TODAY),
    from_dell("Inside, from the front: drives, fans, one processor beside four memory slots, a riser with two card slots, a boot card and the supply.", *_INSIDE, _TODAY),
    from_dell("Dell's rails for the R240, R250 and R260 are 622 mm deep, need 594 mm or more between the front and rear posts, and do not let a server slide out for "
              "repair.", *_RAILS, _TODAY),
    from_other("The R250 was sold with four 3.5-inch disks that slide out while it runs, and also with four or two on cables.", *_R250_GUIDE, _TODAY),
    from_other("One processor of up to eight cores, four memory slots, 128 GB at most. The 700 W supply slides in; the 450 W one is on a cable.", *_GUIDE, _TODAY),
    worked_out("563 less 461.14 is 102 mm, and the same with both front covers on. 461.14 less 426.6 leaves 34 to 35 mm for what stands out behind the rear wall. "
               "The twin takes this to be the end of the supply that slides out."),
    worked_out("Counted only to its rear wall, the R250 would leave 65 mm in the same cabinet. That is still under 75."),
    worked_out("A disk on cables inside the case has no way out while the server runs, so the twin switches the server off to change it. Dell's list calls these disks cabled "
               "and only the small ones hot-swappable."),
    worked_out("That the big sliding disks were given up to save the length is this twin's reading. Dell calls the R260 short and does not say what paid for it."),
    from_other("Hard disks cost far less per terabyte than SSDs. In August 2026 a 30 TB business SSD cost about $22,600 and a similar hard disk $1,216.",
               "Notebookcheck, prices of business SSDs and hard disks",
               "https://www.notebookcheck.net/Enterprise-SSDs-now-cost-18-6x-more-than-HDDs-prices-soar-6-5x-in-a-year.1374822.0.html", "2026-12-30"),
    illustrative("The cabinet: 600 mm from the front rail to the back wall, a shelf to carry the server, and 75 mm for cables to turn a corner. Measure your own."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerEdgeR260.md, and why.
CHANGES = [
    "Dell's rails for this server are 622 mm deep and would not go into the spec's 600 mm cabinet. The server in the story therefore stands on a shelf, and the twin says so.",
    "The spec's question asked about both servers at once. Here the R250 is shown first, and the question is what happens when the R260 takes its place.",
    "The 426.6 mm for the build with the cabled supply is on Dell's own product page as well as on a reseller's copy of the spec sheet. The drawing in the manual could not be read, "
    "so what stands out behind the rear wall on the other build is worked out from the two figures.",
    "The R260's price is left out, because no comparison in the twin uses it.",
]
