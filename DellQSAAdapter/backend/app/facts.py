"""What the QSA adapter twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: A 100-gigabit port, and what the sleeve lets through.
LANES = 4
LANE_GBPS = 25
PORT_GBPS = LANES * LANE_GBPS
LANES_THROUGH = 1

#: The switch of the story, and how many of its ports go up to other switches. Illustrative.
PORTS = 8
LINKS = 4
SMALL_DEVICES = 4

#: Dell's US prices, in dollars.
SLEEVE_PRICE = 265
CABLE_PRICE = 459

_READ = "2026-12-30"
_SHOP = ("Dell US shop, 407-BBZL, QSA adapter", "https://www.dell.com/en-us/shop/transceivers/apd/407-bbzl/wifi-and-networking")
_NVIDIA = ("NVIDIA, MAM1Q00A-QSA28 adapter, product brief", "https://network.nvidia.com/pdf/prod_cables/PB_MAM1Q00A-QSA28_QSFP28_to_SFP28_Adapter.pdf")
_FORUM = ("Dell Community, QSA28 port config on Z9264F", "https://www.dell.com/community/Networking-General/QSA28-port-config-on-Z9264F/td-p/8099939")
_GROUPS = ("Dell Community, port groups of the S5224F-ON",
           "https://www.dell.com/community/en/conversations/networking-general/dell-0wtrd1-transceiver-with-s522f-on-switch/647fa154f4ccf8a8de68a0cf")
_CABLE = ("Dell US shop, 470-ABQF, 2 m copper breakout cable", "https://www.dell.com/en-us/shop/p/APD/470-ABQF/")

FACTS = [
    from_dell("\"QSA Adapter, QSFP+/QSFP28 to SFP/SFP+/SFP28 for select optics only\", $265.00. QSFP28 is the large plug of a 100-gigabit port, SFP28 the small one of 25.",
              *_SHOP, _READ),
    from_dell("The page lists 14 PowerSwitch models for it, among them the S5212F-ON, S5232F-ON, Z9264F-ON and Z9664F-ON. It doesn't say which small modules \"select optics\" are.",
              *_SHOP, _READ),
    from_dell("A Dell engineer on the adapter: \"grabbing\" one of the port's four lanes, and the other three can't be used. The port has to be set as if it were split in four.",
              *_FORUM, _READ),
    from_dell("On a Z9264F-ON a customer found that this setting switches the neighboring port off as well. The thread ends without another way.", *_FORUM, _READ),
    from_dell("On an S5224F-ON each 100-gigabit port is a group of its own, so its setting touches no neighbor.", *_GROUPS, _READ),
    from_other("NVIDIA's adapter of the same kind connects lane 1. \"The three remaining RF channels on the QSFP28 connector are not connected.\" It passes 25, 10 or 1 gigabit and "
               "uses 0.1 W at most.", *_NVIDIA, _READ),
    from_dell("A 2-meter copper cable that splits one 100-gigabit port into four of 25 costs $459.00.", *_CABLE, _READ),
    worked_out("Eight ports have 32 lanes. Four links use 16. Four adapters use 4 and block 12. One split cable carries the same four devices on the 4 lanes of one port."),
    worked_out("Four adapters cost 4 times $265, which is $1,060, and each still needs its small module or cable. One split cable is $459."),
    illustrative("The switch with eight ports, the four links, the devices, the days, and the two buyers."),
]

#: What was built differently from product_specs/DellQSAAdapter.md, and why.
CHANGES = [
    "A sixth step was added: once the four near devices share a cable, one sleeve carries the line to the building across the road. In the spec that building was one of the four, and a cable "
    "of 2 meters could not have reached it.",
    "The clock among the small devices became a test server, because all four ends of a split cable must run at one speed.",
    "The spec asked whether neighbors are affected. A thread on Dell's forum says yes for the Z9264F-ON, and the \"try it yourself\" panel has a switch for it.",
    "That Dell's sleeve is wired like NVIDIA's is no longer only inferred: a Dell engineer describes it the same way.",
    "Which small modules Dell allows, and whether long-distance ones are among them, was not found. The twin says so where it matters.",
]
