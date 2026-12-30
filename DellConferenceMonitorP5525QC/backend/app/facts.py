"""What the P5525QC twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The seven leads of the example room, and where each runs when the computer is on a shelf and when it is in the holder.
WALL, BEHIND, ROOM = "wall", "behind", "room"
LEADS = {
    "screen-mains": (WALL, WALL),
    "computer-mains": (WALL, BEHIND),
    "screen-network": (WALL, WALL),
    "computer-network": (WALL, WALL),
    "picture": (ROOM, BEHIND),
    "usb": (ROOM, BEHIND),
    "visitor": (ROOM, ROOM),
}
USB_C_W = 90

_GUIDE = ("Dell P5525QC User's Guide, a copy on a product-data site", "https://objects.icecat.biz/objects/mmo_122712307_1727960080_3584_4176901.pdf")
_SHEET = ("Dell 55 4K Conference Room Monitor P5525QC data sheet, a copy on a reseller's site",
          "https://dt-shop.sk/media/attachments/dell-55-4k-conference-room-monitor-p5525qc-datasheet.pdf")
_US = ("Dell Pro P 55 4K Monitor (P5525QC), US shop page", "https://www.dell.com/en-us/shop/monitors/apd/dell-pro-p-55-4k-monitor-p5525qc/p5525qc/-")
_UK = ("Dell 55 4K Conference Room Monitor (P5525QC), UK shop page",
       "https://www.dell.com/en-uk/shop/dell-55-4k-conference-room-monitor-p5525qc/apd/210-bntn/monitors-monitor-accessories")

FACTS = [
    from_other("On the back there is a holder \"to hold a Micro Form Factor OptiPlex PC\". The steps are to take it out, put the computer and its power adapter in, lay the "
               "cables in its hooks and slide it back.", *_GUIDE, "2026-12-29"),
    from_other("Number 10 on the back: \"AC power for Micro Optiplex PC power adapter (power rating: 100-240V~50/60HZ 2.4A)\". Number 2 is a slot for a security cable lock, "
               "which is sold separately. The RJ45 socket is for remote management of the screen.", *_GUIDE, "2026-12-29"),
    from_other("77.1 W in normal use and 300 W at most, the second with every USB port loaded. The screen's own mains inlet is rated at 8.3 A. Its USB ports work only while "
               "it is on or in standby.", *_GUIDE, "2026-12-29"),
    from_other("The box holds a separate power lead for joining the computer to the screen.", *_SHEET, "2026-12-27"),
    from_dell("$1,349.99. A \"lockable, powered compartment\" for a Dell Pro Micro. One USB-C lead from a laptop brings its picture and gives it up to 90 W. "
              "(Seen in a stored copy of 2026-12-22.)", *_US, "2026-12-29"),
    from_dell("The same compartment on the UK page. The screen weighs 22.4 kg without its stand.", *_UK, "2026-12-27"),
    worked_out("The 300 W most likely leaves the computer out. At 100 V it is 3 A, and the screen's inlet is rated at 8.3 A, which leaves room for the outlets in its back. Dell does not "
               "say so in words, and this twin adds no watts together."),
    illustrative("The seven leads of the example room, counted from the sockets above, the shelf, the visitor, the cleaner and the two customers."),
]

#: What was built differently from product_specs/DellConferenceMonitorP5525QC.md, and why.
CHANGES = [
    "The room is not a second small drawing beside the screen. The wall, the shelf and the visitor stand around the back of the screen, so that every lead is drawn once.",
    "Dell's guide and service manual do not say whether the outlet for the computer stays live when the screen is switched off, so the twin says that it is open.",
    "The guide names the OptiPlex Micro and the shop page the Dell Pro Micro. No page read lists the models or sizes that fit.",
    "No page read says that the screen passes its network on to the computer, so two network leads stay in the count.",
    "No picture address was found, so there is no comparison with Dell's own drawing.",
]
