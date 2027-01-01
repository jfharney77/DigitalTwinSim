"""What the 10GBASE-T transceiver twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: How far the module carries each speed, in metres of Cat 6A cable.
MODULE_10G_M, MODULE_1G_M = 30, 100
#: How far a copper socket built into a switch carries 10 Gb/s on the same cable.
SOCKET_10G_M = 100
PRICE = 1019
WATTS = 2.4
#: The invented hall: (metres of cable, servers) for each rack, and one place that is free.
RACKS = ((7, 4), (15, 5), (23, 5), (44, 4), (58, 3), (72, 3))
FREE_PLACE_M = 86
SERVERS = sum(n for _, n in RACKS)
CAGES = 48

NEAR = sum(n for m, n in RACKS if m <= MODULE_10G_M)
FAR = SERVERS - NEAR

_SHOP = ("Dell, SFP+ Transceiver 1/10GBASE-T 30 m, rate-adaptive, 407-BDDF", "https://www.dell.com/en-us/shop/transceivers/apd/407-bddf/wifi-and-networking")
_OLD = ("Dell, Transceiver SFP+ 10GBASE-T 30m reach on CAT6a/7, 407-BCWZ", "https://www.dell.com/en-us/shop/transceivers/apd/407-bcwz/wifi-and-networking")
_CDW = ("CDW-G, a shop, on the Gen3.5 module 407-BDCY", "https://www.cdwg.com/product/dell-networking-transceiver-sfp-10gbase-t-up-to-30-m-gen3.5/8424038")
_SHEET = ("Dell Networking Optics Spec Sheet, August 2025, at Andover Consulting Group", "https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf")
_FORUM = ("Dell Community, on SFP-10G-T modules in an S4128F-ON", "https://dell.com/community/en/conversations/networking-general/max-sfp-1g-t-on-dell-s4128f-on-switches/667156c21097f472abbe4ee2")
_EXTREME = ("Extreme Networks, 10GBASE-T Ethernet SFP+ Module", "https://documentation.extremenetworks.com/pluggable/GUID-55346A3F-D21F-410C-B76F-E3083DD19982.shtml")
_WIKI = ("Wikipedia, Category 6 cable", "https://en.wikipedia.org/wiki/Cat_6A")
_READ = "2026-12-30"

FACTS = [
    from_dell(f"The module on sale is the \"SFP+ Transceiver 1/10GBASE-T 30 m, rate-adaptive\", 407-BDDF, at ${PRICE:,}. The shop names one switch for it, the Z9864F-ON, and one server, the XE9785.", *_SHOP, _READ),
    from_dell("An older one, 407-BCWZ, costs $1,089 and is only for the older switch software OS9. It too is made for 30 m.", *_OLD, _READ),
    from_other("Another version, Gen3.5, is no longer sold by one large shop since 20 November 2025.", *_CDW, _READ),
    from_other(f"Dell's sheet gives the module {MODULE_10G_M} m at 10 Gb/s on Cat 6A cable, and {MODULE_1G_M} m at 1 Gb/s. The rate-adaptive one draws {WATTS} W and can settle with the other end on 10, 5, 2.5, 1 or 0.1 Gb/s.", *_SHEET, _READ),
    from_other("The same sheet lists the switches that take such a module. It doesn't list the S4348F-ON or the E3224F-ON, and it says that the number of modules in a switch \"may be limited due to power constraints\".", *_SHEET, _READ),
    from_dell("A buyer asked Dell how many fit into one switch. The two answers were about 20 and 28, and neither was confirmed.", *_FORUM, _READ),
    from_other("Another maker, Extreme Networks, lets such modules fill at most every second cage of its switches, and calls 30 m \"a nominal guide only\".", *_EXTREME, _READ),
    from_other(f"10 Gb/s reach {SOCKET_10G_M} m on Cat 6A cable, which is what a socket built into a switch is made for.", *_WIKI, _READ),
    from_dell("Dell's short-range module for glass fibre \"provides 10GbE connectivity up to 300 m\", so any place in the hall is within its range.",
              "Dell, Transceiver SFP+ 10GbE SR, 300 m, 407-BBPC", "https://www.dell.com/en-us/shop/transceivers/apd/407-bbpc/wifi-and-networking", "2026-12-31"),
    worked_out(f"{NEAR} servers within 30 m and {FAR} beyond make {SERVERS}. {NEAR} modules cost ${NEAR * PRICE:,} and {SERVERS} cost ${SERVERS * PRICE:,}, so the ten for the far servers cost ${FAR * PRICE:,}. "
               f"{SERVERS} modules draw up to {SERVERS * WATTS:.0f} W."),
    illustrative("The hall, its 24 servers, the lengths of the cables, the switch with 48 cages, and the two buyers on the use-case page. The length is always that of the cable, which is longer than the way on foot."),
]

#: What was built differently from product_specs/DellTransceiver10GBaseT.md, and why.
CHANGES = [
    "The spec left open what happens at 60 m. Dell's sheet promises 1 Gb/s up to 100 m, so the middle row of the ledger is now \"only 1 Gb/s is promised\" and no longer just \"too far away\". What a given cable really does is still not known.",
    "The price is that of the module that is on sale now, $1,019, and not the older one's $1,089.",
    "The watts, unknown in the spec, were found: 2.4 W for the rate-adaptive module. A counter for them is on the map.",
    "The spec wanted circles round the switch. The map can't draw circles, so the hall is laid out along one line, to scale, with three bars for the reach.",
    "The switch in the story has no model name. The shop lists the current module only for the Z9864F-ON, which has two cages for it, while Dell's sheet of August 2025 lists many more switches. The page tells the reader to ask.",
    "Open: how many modules may sit in one switch. Dell says that there is a limit and gives no number that could be read.",
]
