"""What the Pro Rugged 10 Tablet twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One invented week of work: how many tasks need which socket.
TASKS = {"scanner": 60, "network": 25, "headset": 15}
#: What an adapter at the side sockets can stand in for.
ADAPTABLE = ("network", "headset")
WEEK = sum(TASKS.values())

PRICE_10 = 3134.09
PRICE_12 = 3561.19
BATTERY_WH = 18
BATTERY_WH_12 = 35.6

_BROCHURE = ("Dell Pro Rugged 10 Tablet, product brochure",
             "https://www.delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/briefs-summaries/dell-pro-rugged-10-tablet-product-brochure-spec-sheet.pdf.external")
_BLOG = ("Dell, Dell Pro Rugged durability explained", "https://www.dell.com/en-us/blog/dell-pro-rugged-durability-explained")
_SETUP = ("Setup and specifications for the Pro Rugged 10, a reseller's copy of Dell's document",
          "https://www.promisegulf.com/wp-content/uploads/2026/04/dell-pro-ruggedtab-10-ra00260-ss-a00-en-us.pdf")
_REVIEW = ("StorageReview, Dell Pro Rugged 10 and 12 review",
           "https://www.storagereview.com/review/dell-pro-rugged-10-12-review-purpose-built-tablets-for-harsh-edge-environments")
_OLD = ("Owner's manual of the Latitude 7030, the 10-inch tablet before this one, page 90",
        "https://www.manualowl.com/m/Dell/Latitude-7030-Rugged-Extreme-Tablet/Manual/723181?page=90")
_SCAN = ("CDW, Zebra DS2278 cordless scanner", "https://www.cdw.com/product/zebra-ds2278-sr-2d-imager-cradle-usb/4814541")

FACTS = [
    from_dell("An optional bay: \"Choose from USB-A, RJ-45, Updated Longer Range Barcode Scanner, Global Headset Jack.\" Beside it are two USB-C sockets and one USB-A socket.",
              *_BROCHURE, "2026-12-30"),
    from_dell("Two batteries of 18 Wh, each changed while the tablet runs. 1,000 nits, from 1.04 kg, a camera of 11 megapixels at the back.", *_BROCHURE, "2026-12-30"),
    from_dell("Rated IP66: tight against dust and against strong jets of water. Tested with drops from 4 feet.", *_BLOG, "2026-12-30"),
    from_other("The bay takes one thing: a 1-gigabit network socket, a USB socket, a headset socket, a barcode scanner or a blank. \"Port covers seal the I/O ports to prevent dust and "
               "moisture from entering and damaging the connectors.\"", *_SETUP, "2026-12-30"),
    from_other("The bay is in the top edge. \"All I/O ports are shielded by covers that require a tactile, secure 'click' to engage the gaskets.\" The 12-inch sister has a second bay at the side, "
               "for an HDMI socket, and two batteries of 35.6 Wh.", *_REVIEW, "2026-12-30"),
    from_other("From $3,134.09, and the 12-inch sister from $3,561.19, from 1.31 kg.", *_REVIEW, "2026-12-30"),
    from_other("On the 10-inch tablet before this one, the scanner in the bay came out only after the back cover, in a section \"intended for authorized service technicians only\". The manual of the new "
               "tablet was not found, so whether its owner can change the module is open.", *_OLD, "2026-12-30"),
    worked_out("60 + 25 + 15 = 100 tasks. Scanner in the bay: 60 in the rain. A second tablet with the network socket: 60 + 25 = 85. Two tablets: 2 × $3,134.09 = $6,268.18, before the modules."),
    worked_out("That an open cover ends the protection is a conclusion from Dell's sentence on what the covers do. No page read says how tight a socket is while a cable is in it. The twin counts the "
               "network socket in the bay as usable in the rain, and that may be too kind."),
    from_other("A separate scanner that works over Bluetooth, the Zebra DS2278, was $489.20 at one shop.", *_SCAN, "2026-12-31"),
    illustrative("The week of 100 tasks: 60 scans, 25 at a network socket and 15 with a wired headset. A scan counts only with the built-in scanner: reading codes with the camera, or with a separate "
                 "scanner over Bluetooth, is left out, and so are wireless headsets. The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellProRugged10Tablet.md, and why.
CHANGES = [
    "The spec asked whether the module can be changed later. For the tablet before this one it was work for a service technician, with the back cover off; for this one no manual was found. The page "
    "says both and calls the choice one to settle before ordering.",
    "The USB module is on the map and in the options and left out of the panel, because none of the three kinds of work needs a second USB socket.",
    "Bluetooth scanners and headsets are named on the page as the cheap way round the problem. The spec did not mention them.",
]
