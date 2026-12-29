"""What the Z9864F-ON twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The machine's published counts.
CAGES = 64
CAGE_GBPS = 800
MAX_PORTS = 320
TOTAL_TBPS = CAGES * CAGE_GBPS / 1000

_SPEC = ("Dell PowerSwitch Z9864F-ON spec sheet",
         "https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/dell-powerswitch-z9864f-on-spec-sheet.pdf")
_GUIDE = ("Dell Z9864F-ON Installation Guide, Introduction",
          "https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us")
_REVIEW = ("StorageReview, Dell PowerSwitch Z9864F-ON 800GbE lab report",
           "https://www.storagereview.com/review/dell-powerswitch-z9864f-on-800gbe-lab-report")

FACTS = [
    from_dell("64 cages of 800 Gb/s in 2U, for OSFP112 plugs. With split cables the switch stops at \"a maximum of 320 ports\".", *_SPEC, "2026-12-29"),
    from_dell("Port counts: 64 at 800G, 128 at 400G, 256 at 200G, 320 at 100G.", *_GUIDE, "2026-12-27"),
    from_dell("165.2 MB of packet buffer in two halves. 1,500 W typical with copper cables on every port, 2,848 W at most.", *_SPEC, "2026-12-29"),
    from_dell("Two power supplies back each other up on 200 to 240 V only. On a low-voltage outlet the switch needs both.", *_GUIDE, "2026-12-27"),
    from_dell("Four fan modules, and the switch runs with one of them out. Air can be ordered in either direction.", *_SPEC, "2026-12-29"),
    from_other("\"Dell's 320-port ceiling limiting 8x100G to 40 cages at once.\" The chip is one Broadcom Tomahawk 5.", *_REVIEW, "2026-12-29"),
    worked_out("The limit of 320 is taken to count every port, split or whole. So 36 cages in eighths and 28 whole ones use 316 ports. Dell's "
               "pages do not say whether some cages must stay together, so check that order with Dell before cabling it."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerSwitchZ9864F.md, and why.
CHANGES = [
    "The spec asked whether 320 is a limit for the whole chip or for each group of cages. Dell's pages still do not say, so the twin counts for the whole chip "
    "and says so beside the numbers.",
]
