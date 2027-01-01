"""What the MD2424 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The shelf.
DRIVES = 24
#: The story's own numbers, all illustrative.
TOTAL_TB = 200
SHELF_TB = 180
SERVER_TB = TOTAL_TB - SHELF_TB
MOVE_MIN = 40
IMPORT_MIN = 10
WORK_MIN = MOVE_MIN + IMPORT_MIN

_RULES = ("Dell PowerVault MD24xx Support Matrix, Storage enclosure rules",
          "https://www.dell.com/support/manuals/en-us/storage-md2424/md24xx_sm/storage-enclosure-rules?guid=guid-21e333a5-afb7-40c9-a35c-1e95a5f47775&lang=en-us")
_OVERVIEW = ("Dell PowerVault MD2412 and MD2424 Owner's Manual, System overview",
             "https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/system-overview?guid=guid-cb28f57e-697e-48cb-81a5-7b0451fb03af&lang=en-us")
_CABLES = ("Dell PowerVault MD2412 and MD2424 Owner's Manual, Connect SAS cables",
           "https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/connect-sas-cables?guid=guid-62b2dfc4-2213-49fc-9550-3df27b38475e&lang=en-us")
_SHOP = ("Dell's shop, PowerVault MD series", "https://www.dell.com/en-us/shop/ipovw/storage-mdseries")
_FOREIGN = ("Dell support article 000225870, foreign configuration on all drives of an MD24xx",
            "https://www.dell.com/support/kbdoc/en-us/000225870/md24xx-series-foreign-configuration-on-all-drives")
_PERC10 = ("Dell PowerEdge RAID Controller 10 User's Guide, PERC H740P and H840",
           "https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf")

FACTS = [
    from_dell("\"An enclosure can only be attached to a single server.\" Its drives can't be split between two.", *_RULES, "2026-12-30"),
    from_dell("2U with 24 drives of 2.5 inches standing side by side, two management modules and two power supplies.", *_OVERVIEW, "2026-12-30"),
    from_dell("\"Both EMMs must be connected to the server for the enclosure to function properly.\" An EMM is one of the two management modules, so there are always two cables.", *_CABLES, "2026-12-30"),
    from_dell("Drives that a RAID card doesn't know are called foreign. Dell says that such a set \"can be imported immediately to get data access back\".", *_FOREIGN, "2026-12-30"),
    from_dell("Disks can be moved from one RAID card to another, the first card has to be offline, and the new card marks them as foreign. That is written for the generation of the PERC H840, one of the cards "
              "this shelf works with. Moving to an older generation of card is not supported.", *_PERC10, "2026-12-30"),
    from_dell("The same guide says that what a card had accepted and not yet written is kept in the card's own memory without power, until the server starts again.", *_PERC10, "2026-12-30"),
    from_dell("Up to eight shelves on one PERC H965e, and one such card to a server.", *_RULES, "2026-12-30"),
    from_dell("From $11,399.01, on sale in Dell's US shop.", *_SHOP, "2026-12-30"),
    from_dell("A PowerVault ME5, which has controllers of its own, serves several servers. With two controllers, one takes over from the other with little interruption.",
              "PowerVault ME5 Series: VMware vSphere Best Practices, Direct-attached storage",
              "https://infohub.delltechnologies.com/l/dell-powervault-me5-series-vmware-vsphere-best-practices/direct-attached-storage-14", "2026-12-31"),
    illustrative("180 TB on the shelf and 20 TB inside the server, 40 minutes to find somebody and move the cables, 10 minutes to import, and a new mainboard on the third day."),
    worked_out("The spare server is ready, has the same kind of RAID card and a program that can use the data. Without those, the wait is longer than the 50 minutes here."),
]

#: What was built differently from product_specs/DellPowerVaultMD2424.md, and why.
CHANGES = [
    "Moving a whole shelf to another server was only known from memory. Dell's guide for the PERC H840 generation now supports it: disks move between cards, arrive as foreign and are imported. The same text "
    "for the newer H965e was not found, and neither was a page on moving from an H840 to an H965e. So the twin asks for the same kind of card and says which card the guide is for.",
    "The spec asked what happens to writes still in the first card's memory. Dell says the card keeps them. What becomes of them once another card has taken over the drives was not found, so the twin "
    "shows that memory as a block, keeps 'lost' at 0 for what is on the drives, and tells the reader to check the last moments of work.",
    "The test that one module can fail without any change was dropped. Dell calls the modules redundant and also says that both must be connected for the shelf to work properly.",
    "Dell's pages disagree on plain cards: the rules page says eight shelves on an HBA355e or HBA465e, the cabling page says four MD2424. The twin uses neither number in its arithmetic and names both in the options.",
]
