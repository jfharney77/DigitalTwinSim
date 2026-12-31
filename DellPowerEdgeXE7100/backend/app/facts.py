"""What the XE7100 twin rests on, and how each thing is known. Weights in kilograms."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One server with everything in it, and what is in it.
SERVER_KG = 142.81
DISKS = 100
DISK_KG = 0.67
#: How many fit in the rack.
FIT = 8

#: Dell's 42-unit rack: its own weight, and what it may carry standing and rolling.
RACK_KG = 124
STANDING_KG = 1360
ROLLING_KG = 1020
#: Two switches of 10 kg and two power strips of 5 kg.
GEAR_KG = 30

_OWNER = ("Dell PowerEdge XE7100 Installation and Service Manual, chassis weight",
          "https://dl.dell.com/topicspdf/poweredge-xe7100_owners-manual_en-us.pdf")
_GUIDE = ("Dell PowerEdge XE7100, XE7440 and XE7420 Technical Guide",
          "https://i.dell.com/sites/csdocuments/Product_Docs/en/poweredge-xe7100-xe7440-xe7420-technical-guide.pdf")
_BLOG = ("The PowerEdge XE7100 improves scalability and efficiency, Dell blog",
         "https://www.dell.com/en-sg/blog/the-poweredge-xe7100-significantly-improves-scalability-and-efficiency/")
_RACK = ("Rack enclosures, Dell", "https://www.dell.com/en-us/shop/povw/rack-enclosures")
_STH = ("ServeTheHome, Dell EMC PowerEdge XE7100",
        "https://www.servethehome.com/dell-emc-poweredge-xe7100-100-drive-top-loading-storage-server/")
_RATING = ("Schneider Electric, static, dynamic and shipping loads of a NetShelter", "https://www.se.com/us/en/faqs/FA294888")
_OWN = ("Schneider Electric, can the load rating of a cabinet be exceeded", "https://www.se.com/us/en/faqs/FA368023")
_DISK = ("Seagate Exos X16 data sheet", "https://www.seagate.com/files/www-content/datasheets/pdfs/exos-x16-DS2011-1-1904US-en_IN.pdf")
_TODAY = "2026-12-29"

FACTS = [
    from_dell("One server weighs 142.81 kg at most, \"with all sleds and drives\". The same table gives 341.84 pounds, which does not match; the twin uses the kilograms. When disks come out, "
              "Dell asks for each one's slot to be noted, so that it goes back into the same place.", *_OWNER, _TODAY),
    from_dell("100 disks of 3.5 inches in 5 rack units, on sliding rails, in a rack 1,070 mm deep. Inside is one wide server or two half ones.", *_GUIDE, _TODAY),
    from_dell("Eight of them in a rack of 42 units make 800 disks.", *_BLOG, _TODAY),
    from_dell("Dell's NetShelter SX rack of 42 units weighs 124 kg. It carries 1,360 kg standing (static load) and 1,020 kg while it is moved (dynamic load).", *_RACK, _TODAY),
    from_other("Dell told the reviewer that its standard rack is fine for eight, standing, with a small margin, and that the rack's own weight counts. A network switch weighed about 22 pounds.",
               *_STH, _TODAY),
    from_other("The rack's maker: the rolling limit is for the equipment in the rack, on a level and smooth floor. To move a rack that is over it, equipment has to be taken out first. A third, separate "
               "limit applies to shipping.", *_RATING, _TODAY),
    from_other("The rack's maker again: no limit may be exceeded, and the limits \"do not include the weight of the cabinet\".", *_OWN, _TODAY),
    from_other("A 3.5-inch disk of 16 TB weighs 670 g.", *_DISK, _TODAY),
    worked_out("Six servers weigh 857 kg, seven 1,000 and eight 1,142. A hundred disks weigh 67 kg."),
    worked_out("The sources disagree on whether the rack's own 124 kg count. The twin counts them for standing, as Dell told the reviewer, and not for rolling, as the maker says. Counted both "
               "times, six servers may still be rolled and seven may not, so the story stays the same."),
    worked_out("With seven servers and nothing else at all in it, the rack would be 20 kg under the rolling limit. One pair of switches uses that up."),
    from_other("One tall power strip for a rack, with 24 outlets, weighs 5.17 kg.",
               "CyberPower PDU30MVT24F",
               "https://www.cyberpowersystems.com/product/pdus/metered/pdu30mvt24f/", "2026-12-30"),
    illustrative("Two strips of 5 kg and two switches of 10 kg make 30 kg. Rails and cables would come on top."),
    from_other("The XE7100 came out in October 2020.",
               "TechTarget, Dell EMC PowerEdge XE7100",
               "https://www.techtarget.com/searchdatacenter/news/252490325/Dell-EMC-PowerEdge-XE7100-seeks-to-corral-unstructured-data", "2026-12-30"),
    illustrative("The room where the rack was filled, the move, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerEdgeXE7100.md, and why.
CHANGES = [
    "The spec counted the rack's own weight towards the rolling limit. The rack's maker says the limit is for the equipment only. By that rule seven bare servers would pass with 20 kg to spare, "
    "so the twin puts two switches and two power strips in the rack, 30 kg. The seventh server is then the one that ends the rolling under either rule.",
    "The rack is Dell's own: 124 kg, 1,360 kg standing and 1,020 kg rolling, as Dell's page has it, in place of the reviewer's 134, 1,361 and 1,021.",
    "A disk weighs 0.67 kg, from a maker's data sheet, in place of 0.7 from memory.",
    "The rack is moved between two rooms and not from a van down a ramp, because the rolling limit holds only on a level, smooth floor.",
    "In the last step the disks of three servers come out, and not all 800. That is the least that brings the rack under the limit, counted in whole servers.",
    "No picture of Dell's was found, so none is shown.",
]
