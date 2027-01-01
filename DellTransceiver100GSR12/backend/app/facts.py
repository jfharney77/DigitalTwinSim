"""What the SR1.2 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The bundle in the wall, and what one 100 Gb/s link takes of it.
FIBRES = 12
LINK_GBPS = 100
SR4_LIT = 8
SR12_LIT = 2
#: How far each kind goes, in meters, by class of fibre. The SR4 has no entry for OM5.
REACH_M = {"SR4": {"OM3": 70, "OM4": 100}, "SR1.2": {"OM3": 70, "OM4": 100, "OM5": 150}}
#: Dell's shop in the United States, one piece. A link needs two.
PRICE_USD = {"SR4": 1500, "SR1.2": 1782}

_SHEET = ("Dell EMC Networking Optics Spec Sheet 2025, a reseller's copy", "https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf")
_SR12 = ("Dell's shop, 100GbE SR1.2 transceiver", "https://www.dell.com/en-us/shop/p/APD/407-BCXH/")
_SR4 = ("Dell's shop, 100GbE SR4 transceiver", "https://www.dell.com/en-us/shop/p/APD/407-BBWV/")
_BIDI = ("Dell's shop, 100GbE BiDi transceiver",
         "https://dell.com/en-us/shop/networkingtransceiver100gbe-qsfp28-bidi-850-900nm-lc-duplex-mmf-customer-kit/apd/407-bbym/wifi-and-networking")
_CISCO = ("Cisco, 100G SR1.2 BiDi transceiver at a glance",
          "https://www.cisco.com/c/en/us/products/collateral/interfaces-modules/transceiver-modules/100gbps-bidi-plug-transceiver-aag.html")
_FLUKE = ("Fluke Networks, A closer look at 8-fiber MPO solutions", "https://www.flukenetworks.com/blog/cabling-chronicles/closer-look-8-fiber-mpo-solutions")
_FS = ("FS, Base-8 and Base-12 cabling", "https://community.fs.com/blog/base-8-vs-base-12-mtp-mpo-cabling-system.html")

FACTS = [
    from_dell("The SR1.2 costs $1,782.00 and has a small plug with two fibres (duplex LC). It fits the MX9116n, S4300-ON and Z9664F-ON switches and a number of servers.", *_SR12, "2026-12-30"),
    from_dell("The usual SR4 costs $1,500.00 and has a broad plug that holds a whole bundle (MPO-12).", *_SR4, "2026-12-30"),
    from_dell("The BiDi costs $3,500.00 and has the same small plug as the SR1.2.", *_BIDI, "2026-12-30"),
    from_other("The SR1.2 uses light of 850 and 908 nanometres. It reaches 70 m on OM3 fibre, 100 m on OM4 and 150 m on OM5, and takes 3.5 W.", *_SHEET, "2026-12-30"),
    from_other("The SR1.2 works only with another SR1.2, or as a quarter of a certain 400 Gb/s transceiver. It does not work with the BiDi.", *_SHEET, "2026-12-30"),
    from_other("The SR4 reaches 70 m on OM3 and 100 m on OM4, also with 3.5 W. It can be split into four links of 25 Gb/s. For the SR1.2 no split is listed.", *_SHEET, "2026-12-30"),
    from_other("A 100 Gb/s SR4 link uses 8 of the 12 fibres, four to send and four to receive. The other four are unused.", *_FLUKE, "2026-12-30"),
    from_other("A twelve-fibre bundle can be opened out into six pairs with small plugs.", *_FS, "2026-12-30"),
    from_other("Cisco sells the same kind: two streams of 50 Gb/s over two fibres. It says too that it doesn't work with the older BiDi.", *_CISCO, "2026-12-30"),
    worked_out(f"Twelve fibres are six pairs, so {FIBRES // SR12_LIT} links and 600 Gb/s. Two transceivers cost $3,564 for the SR1.2 and $3,000 for the SR4, a difference of $564 a link."),
    from_other("\"Each fiber carries transmit and receive at two different wavelengths.\" Cisco says so of its two-way transceivers, the SR1.2 among them.",
               "Cisco, best practices for two-way multimode transceivers", "https://www.cisco.com/c/en/us/products/collateral/interfaces-modules/transceiver-modules/best-practices-multimode-bidi-plug-transceiver-wp.html", "2026-12-31"),
    from_other("In a plug for twelve fibres of which eight are used, \"the center 4 fiber locations (of the 12 fiber positions) are not used\".",
               "CommScope, MPO8 and MPO12/8", "https://www.commscope.com/blog/2026/is-there-a-difference-between-mpo8-and-mpo128/", "2026-12-31"),
    illustrative("The building, the twelve fibres in its wall, the failed transceiver, and the two customers. What the panels cost is not in the twin."),
]

#: What was built differently from product_specs/DellTransceiver100GSR12.md, and why.
CHANGES = [
    "The twelve fibres are drawn as twelve rows, and a row in two colours is a fibre with light both ways. The spec has two pictures one above the other; here the same wall changes from step to step.",
    "The plugs of the usual kind use the four outer fibres on each side, and the four in the middle stay dark. The spec didn't say which, and CommScope's page does.",
    "The reach, the colours and what works with what still come from a reseller's copy of Dell's sheet. A guide on Dell's own site was read for it and doesn't name this transceiver.",
    "The spec asked what the switch shows when the wrong spare is put in. That was not found, so the twin says only that the link stays dark.",
    "The spec asked whether error correction must be on. Cisco says that its transceiver of the same kind uses it. Dell's sheet doesn't say, so it is an open point for a buyer.",
]
