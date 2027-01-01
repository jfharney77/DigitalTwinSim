"""What the Connectrix DS-7730B twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The front: ordinary holes, and holes that take an optic with two links.
ORDINARY, DOUBLE, PER_DOUBLE = 96, 16, 2
HOLES = ORDINARY + DOUBLE
LINKS = ORDINARY + DOUBLE * PER_DOUBLE
#: Links paid for: what the switch comes with, and the three lots.
FIRST, LOT_ORDINARY, LOTS_ORDINARY, LOT_DOUBLE = 48, 24, 2, 32

_SHEET = ("Connectrix DS-7730B spec sheet (H18424)",
          "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18424-connectrix-b-series-ds-7700b-ss.pdf")
_LIST = ("Dell, Connectrix switches", "https://www.dell.com/en-us/lp/dt/storage-connectrix-switches")
_OPTIC = ("Broadcom, 64G SFP-DD transceiver product brief", "https://docs.broadcom.com/doc/SFP-DD-64G-SWL-PB")
_FAQ = ("Broadcom, Gen 7 switch questions and answers", "https://docs.broadcom.com/doc/Gen7-Switch-FAQ")
_CABLING = ("Broadcom, High-Density Cabling Design Guide", "https://docs.broadcom.com/doc/HD-Cabling-DG")
_USER = ("IBM community, Brocade Gen 7 SFP-DD ports", "https://community.ibm.com/community/user/blogs/nezih-boyacioglu/2022/09/21/brocade-gen7-64g-san-switch-sfp-dd-ports")

FACTS = [
    from_dell("2U with 96 ordinary ports and 16 double ones that give 32 more, 128 links of 64G in all. 48 are paid for at the start. Two lots of 24 and one of 32 can be "
              "added \"in any order and combination\".", *_SHEET, "2026-12-30"),
    from_dell("969 W with all 128 links at 64G, 364 W with no optics. Two supplies that back each other up, three fan units, and air in either direction.", *_SHEET, "2026-12-30"),
    from_dell("Two rack units, 48 ports and up to 128, up to 64 Gb/s.", *_LIST, "2026-12-30"),
    from_other("\"Each transceiver supports two independent connections of 64G Fibre Channel\". It has two SN plugs and can be changed while the switch runs. It "
               "reaches up to 100 metres.",
               *_OPTIC, "2026-12-30"),
    from_other("\"Each SFP-DD port can accommodate SFP+ transceivers or SFP-DD transceivers.\" An ordinary optic in a double port gives one link and not two. The double "
               "optic \"is deeper and cannot be installed into the regular SFP+ ports\".", *_FAQ, "2026-12-30"),
    from_other("One of the two cables can be pulled out by itself: the optic \"is locked into the cage and does not come out unless you pull the optic handle\". To connect "
               "cables to an empty double optic, the guide has it taken out of the switch first.", *_CABLING, "2026-12-30"),
    from_other("The small plugs need cables of their own, and a user reports that these do not come with the switch.", *_USER, "2026-12-30"),
    worked_out("96 + 16 is 112 holes. 96 + 2 x 16 is 128 links. 48 + 24 + 24 + 32 is 128."),
    worked_out("Pulling a double optic darkens both of its links, because it is one part and comes out as one. No page read says so in these words."),
    illustrative("The servers called A and B, where their cables go, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellConnectrixDS7730B.md, and why.
CHANGES = [
    "The ledger has three rows where the spec had two. \"Not in use\" is split into links not paid for and links paid for and dark, because the second kind is what "
    "steps 3 and 5 are about. The total is still 128.",
    "A sixth step was added to the act: the same repair when both paths of one server share the optic. The spec only mentions that case, and it is the one that hurts.",
    "The spec's question was about that last case. The question has to come just before the signature beat, which is about two links in one hole, so another one was written. "
    "The spec's case is the last stop of the tour.",
    "The spec asked whether one of the two plugs can be taken out alone. Broadcom's cabling guide says yes, so a broken cable costs one link and only a broken optic costs two.",
    "Still open: how the switch numbers the two links of one optic. None of the pages read says, so no port numbers are shown.",
]
